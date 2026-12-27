"""Notices arrive at once over /ws (REQ-23 AC9, STR-71).

Both places that write a notification row, `notify.queue.add` and the sweep in `notify.due`, issue
`NOTIFY user_notices` with `{"user_id": <id>}` in the same transaction. Each API copy hears it at
the commit and sends `{"notices": true}` to that user's ticketed pages, which load the list again.
The on-screen outbid notice of REQ-5 AC5 still comes as before.
"""

import asyncio
import json
import os
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from websockets.asyncio.client import connect

from app.auctions import bidding, closing
from app.db.engine import make_engine, make_sessions
from app.db.models import User, Watch
from app.notify import due, queue
from app.settings import get_settings
from tests.auctions.test_closing import end_now
from tests.auctions.test_extension import ends_in
from tests.live import test_live
from tests.live.test_live import Viewer, app_origin, bid, publish
from tests.live.test_own_status import headers_of, ticket_for
from tests.support.servers import port

pytestmark = pytest.mark.anyio

NOTICES = {"notices": True}

copy = test_live.copy
second_copy = test_live.second_copy
people = test_live.people


@asynccontextmanager
async def page(
    ticket: str | None, *lots: int, on: int | None = None
) -> AsyncIterator[Viewer]:
    """An open page on the copy at port `on`, that has sent its first message."""
    async with connect(
        f"ws://127.0.0.1:{on or port(4)}/ws",
        origin=app_origin(),  # type: ignore[arg-type]
        open_timeout=5,
    ) as socket:
        first: dict[str, Any] = {"lots": list(lots)}
        if ticket is not None:
            first["ticket"] = ticket
        await socket.send(json.dumps(first))
        viewer = Viewer(socket)
        # The API has read the ticket once its first answer can come.
        await asyncio.sleep(0.3)
        yield viewer


async def heard(viewer: Viewer, seconds: float) -> list[dict[str, Any]]:
    return [message for _, message in await viewer.all_for(seconds)]


async def notice_within(viewer: Viewer, seconds: float = 1.0) -> dict[str, Any]:
    """The first message that is not a lot's state, within `seconds`."""
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        try:
            message = await viewer.next(left)
        except TimeoutError:
            break
        if "lot_number" not in message:
            return message
    raise AssertionError(f"no notices sign in {seconds}s")


async def no_notice_for(viewer: Viewer, seconds: float = 1.0) -> None:
    got = await heard(viewer, seconds)
    assert [message for message in got if "lot_number" not in message] == []


@asynccontextmanager
async def listening() -> AsyncIterator[psycopg.AsyncConnection[Any]]:
    """A connection of the test's own that LISTENs on `user_notices`."""
    url = os.environ["DATABASE_URL"]
    async with await psycopg.AsyncConnection.connect(
        url, autocommit=True
    ) as connection:
        await connection.execute("LISTEN user_notices")
        yield connection


async def payloads(
    connection: psycopg.AsyncConnection[Any], seconds: float = 1.0
) -> list[str]:
    got: list[str] = []
    async for notice in connection.notifies(timeout=seconds):
        assert notice.channel == "user_notices"
        got.append(notice.payload)
    return got


@pytest.fixture
async def sessions() -> AsyncIterator[Any]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


async def test_outbid_on_another_page_sends_the_sign_within_a_second_and_the_notice_as_before(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    theo, priya = people["Theo Lind"], people["Priya Raman"]
    bid_on = await publish(db, theo, 2001)
    await publish(db, theo, 2002)
    await bid(db, bid_on, priya, 12_000_00)
    async with (
        page(await ticket_for(client, db, priya), 2002) as one,
        page(await ticket_for(client, db, priya)) as other,
    ):
        await heard(one, 0.5)
        await heard(other, 0.5)
        outbid_at = time.monotonic()
        await bid(db, bid_on, people["Sam Ortiz"], 20_000_00)
        for viewer in (one, other):
            assert await notice_within(viewer) == NOTICES
            assert time.monotonic() - outbid_at < 1
        # REQ-5 AC5: the lot's own message still says she is outbid, with its title.
        got = await heard(one, 1.0)
        assert {
            (m["lot_number"], m["standing"], m["title"]) for m in got if "standing" in m
        } == {(2001, "outbid", "Lot 2001")}


async def test_the_winner_and_the_loser_each_get_the_sign_within_a_second_of_the_close(
    copy: FastAPI,
    client: AsyncClient,
    db: AsyncSession,
    sessions: Any,
    people: dict[str, User],
) -> None:
    priya, sam = people["Priya Raman"], people["Sam Ortiz"]
    auction = await publish(db, people["Theo Lind"], 2001)
    await bid(db, auction, priya, 12_000_00)
    await bid(db, auction, sam, 20_000_00)
    async with (
        page(await ticket_for(client, db, priya)) as loser,
        page(await ticket_for(client, db, sam)) as winner,
    ):
        await heard(loser, 0.5)
        await heard(winner, 0.5)
        await end_now(db, auction)
        closed_at = time.monotonic()
        await closing.close_due(sessions)
        for viewer in (winner, loser):
            assert await notice_within(viewer) == NOTICES
            assert time.monotonic() - closed_at < 1


async def test_a_bid_whose_transaction_rolls_back_sends_no_sign(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    priya = people["Priya Raman"]
    auction = await publish(db, people["Theo Lind"], 2001)
    await bid(db, auction, priya, 12_000_00)
    async with (
        listening() as connection,
        page(await ticket_for(client, db, priya)) as viewer,
    ):
        await heard(viewer, 0.5)
        await bidding.place(db, auction, people["Sam Ortiz"].id, 20_000_00, uuid4())
        await db.rollback()
        await no_notice_for(viewer)
        assert await payloads(connection, 0.2) == []


async def test_the_sweeps_ending_soon_row_reaches_the_users_pages(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    ana = people["Ana Wu"]
    auction = await publish(db, people["Theo Lind"], 2001)
    db.add(Watch(user_id=ana.id, auction_id=auction))
    await db.commit()
    await ends_in(db, auction, timedelta(minutes=30))
    async with (
        listening() as connection,
        page(await ticket_for(client, db, ana)) as viewer,
    ):
        await heard(viewer, 0.5)
        await due.due(db)
        assert await notice_within(viewer) == NOTICES
        assert await payloads(connection, 0.5) == [json.dumps({"user_id": ana.id})]


async def test_the_sign_reaches_a_page_on_another_api_copy_within_a_second(
    copy: FastAPI,
    second_copy: int,
    client: AsyncClient,
    db: AsyncSession,
    people: dict[str, User],
) -> None:
    priya = people["Priya Raman"]
    auction = await publish(db, people["Theo Lind"], 2001)
    await bid(db, auction, priya, 12_000_00)
    async with page(await ticket_for(client, db, priya), on=second_copy) as viewer:
        await heard(viewer, 0.5)
        outbid_at = time.monotonic()
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        assert await notice_within(viewer) == NOTICES
        assert time.monotonic() - outbid_at < 1


async def test_the_browser_gets_only_the_sign_and_the_database_only_the_user_id(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    priya = people["Priya Raman"]
    auction = await publish(db, people["Theo Lind"], 2001)
    await bid(db, auction, priya, 12_000_00)
    async with (
        listening() as connection,
        page(await ticket_for(client, db, priya)) as viewer,
    ):
        await heard(viewer, 0.5)
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        raw = await asyncio.wait_for(viewer.socket.recv(), 1)
        while "lot_number" in json.loads(raw):
            raw = await asyncio.wait_for(viewer.socket.recv(), 1)
        assert json.loads(raw) == NOTICES
        assert [json.loads(p) for p in await payloads(connection, 0.5)] == [
            {"user_id": priya.id}
        ]


async def test_another_users_pages_and_a_visitors_page_hear_nothing(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    theo, priya, ana = people["Theo Lind"], people["Priya Raman"], people["Ana Wu"]
    auction = await publish(db, theo, 2001)
    await bid(db, auction, priya, 12_000_00)
    async with (
        page(await ticket_for(client, db, ana), 2001) as someone_else,
        page(None, 2001) as visitor,
        page(await ticket_for(client, db, priya)) as hers,
    ):
        for viewer in (someone_else, visitor, hers):
            await heard(viewer, 0.5)
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        assert await notice_within(hers) == NOTICES
        await no_notice_for(someone_else)
        await no_notice_for(visitor)


async def test_a_confirmation_email_row_reloads_the_list_and_lights_no_dot(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    priya = people["Priya Raman"]
    async with page(await ticket_for(client, db, priya)) as viewer:
        await heard(viewer, 0.3)
        await queue.add(db, "confirm_email", 1, user_id=priya.id)
        await db.commit()
        assert await notice_within(viewer) == NOTICES
    answer = await client.get("/api/notices", headers=await headers_of(db, priya))
    assert answer.status_code == 200
    assert answer.json()["has_new"] is False


async def test_asking_again_for_the_same_email_sends_no_second_sign(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    priya = people["Priya Raman"]
    await queue.add(db, "confirm_email", 1, user_id=priya.id)
    await db.commit()
    async with listening() as connection:
        await queue.add(db, "confirm_email", 1, user_id=priya.id)
        await db.commit()
        assert await payloads(connection, 0.5) == []
