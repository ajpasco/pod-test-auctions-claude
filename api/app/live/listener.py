"""This copy's own connection that LISTENs for committed auction changes, ended sessions and new
notices.
PostgreSQL sends a NOTIFY only when its transaction commits, to every copy's connection (spec,
"Live updates")."""

import asyncio
import json
import logging

import psycopg
from psycopg import sql

from app.accounts import sessions
from app.auctions.bidding import CHANNEL
from app.live.hub import Hub
from app.notify import queue

# How long the API waits at start for its first LISTEN, and between tries after a lost one.
START_WAIT, RETRY_WAIT = 5.0, 1.0
log = logging.getLogger(__name__)


async def start(url: str, hub: Hub) -> asyncio.Task[None]:
    """Listens until stopped. Returns once listening, or after START_WAIT if the database is not
    there yet; it keeps trying."""
    listening = asyncio.Event()
    task = asyncio.create_task(_listen(url, hub, listening))
    try:
        await asyncio.wait_for(listening.wait(), START_WAIT)
    except TimeoutError:
        log.warning("live updates are waiting for the database")
    return task


async def stop(task: asyncio.Task[None]) -> None:
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


async def _listen(url: str, hub: Hub, listening: asyncio.Event) -> None:
    while True:
        try:
            async with await psycopg.AsyncConnection.connect(
                url, autocommit=True, connect_timeout=5
            ) as connection:
                for channel in (CHANNEL, sessions.CHANNEL, queue.CHANNEL):
                    await connection.execute(
                        sql.SQL("LISTEN {}").format(sql.Identifier(channel))
                    )
                listening.set()
                # Changes, ended sessions and notices while no one was listening are dealt with now.
                hub.changed_all()
                hub.signed_out_any()
                hub.notices_any()
                async for notice in connection.notifies():
                    if notice.channel == sessions.CHANNEL:
                        if (user_id := _id_of(notice.payload, "user_id")) is not None:
                            hub.signed_out(user_id)
                    elif notice.channel == queue.CHANNEL:
                        if (user_id := _id_of(notice.payload, "user_id")) is not None:
                            hub.notices(user_id)
                    elif (
                        auction_id := _id_of(notice.payload, "auction_id")
                    ) is not None:
                        hub.changed(auction_id)
        except psycopg.OperationalError:
            log.exception("the live updates' database connection was lost")
        await asyncio.sleep(RETRY_WAIT)


def _id_of(payload: str, key: str) -> int | None:
    try:
        found = json.loads(payload)[key]
    except ValueError, KeyError, TypeError:
        return None
    return found if isinstance(found, int) else None
