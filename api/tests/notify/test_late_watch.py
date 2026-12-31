"""A watch or a first bid inside a lot's last hour gets its ending-soon email and notice at once,
not only from the minute sweep (STR-82: BUG-192; REQ-7 AC2, REQ-23 AC4)."""

from datetime import timedelta

import pytest
from httpx import AsyncClient
from procrastinate.testing import InMemoryConnector
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks
from app.db.models import Notification
from app.jobs import Job
from tests.auctions.test_bidding import Bidder, People, look_again
from tests.notify.conftest import Postmark
from tests.notify.test_bidding_emails import (
    ENDING,
    email_of,
    ending_in,
    lot,
    people,
    turn_off,
    with_subject,
)
from tests.notify.test_notices import read
from tests.support.tasks import run_tasks

__all__ = ["lot", "people"]

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]


async def watch(client: AsyncClient, bidder: Bidder, auction_id: int) -> list[Job]:
    """Watches as the heart does. Gives the jobs the API queued."""
    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue):
        client.cookies.clear()
        response = await client.put(
            f"/api/auctions/{auction_id}/watch", headers=bidder.headers
        )
    assert response.status_code == 204, response.text
    return [Job(job["task_name"], job["args"]) for job in queue.jobs.values()]


async def bid_jobs(bidder: Bidder, auction_id: int, maximum_cents: int) -> list[Job]:
    """Bids as the form does. Gives the jobs the API queued."""
    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue):
        await bidder.accepted(auction_id, maximum_cents)
    return [Job(job["task_name"], job["args"]) for job in queue.jobs.values()]


async def ending_soon_job(db: AsyncSession, bidder: Bidder) -> Job:
    """The send of the person's one ending-soon row."""
    await look_again(db)
    (notification_id,) = await db.scalars(
        select(Notification.id).where(
            Notification.user_id == bidder.user_id,
            Notification.kind == "ending_soon",
        )
    )
    return Job("send_notification", {"notification_id": notification_id})


async def rows(db: AsyncSession, bidder: Bidder) -> int:
    await look_again(db)
    count = await db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(
            Notification.user_id == bidder.user_id,
            Notification.kind == "ending_soon",
        )
    )
    return count or 0


async def notices(client: AsyncClient, bidder: Bidder) -> list[str]:
    return [
        notice["kind"] for notice in (await read(client, bidder.headers))["notices"]
    ]


async def test_a_watch_30_seconds_before_the_close_sends_at_once(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    people: People,
    lot: int,
    postmark: Postmark,
) -> None:
    priya = await people("Priya Raman")
    await ending_in(db, lot, timedelta(seconds=30))
    jobs = await watch(client, priya, lot)
    # The watch itself asked for the send; no sweep has run.
    assert jobs == [await ending_soon_job(db, priya)]
    await run_tasks(sessions, *jobs)
    assert with_subject(postmark, ENDING) == [await email_of(db, priya)]
    assert await notices(client, priya) == ["ending_soon"]


async def test_with_ending_soon_emails_off_the_notice_is_still_listed(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    people: People,
    lot: int,
    postmark: Postmark,
) -> None:
    priya = await people("Priya Raman")
    await turn_off(db, priya, "ending_soon")
    await ending_in(db, lot, timedelta(seconds=30))
    jobs = await watch(client, priya, lot)
    assert jobs == [await ending_soon_job(db, priya)]
    await run_tasks(sessions, *jobs)
    await look_again(db)
    skipped = await db.scalar(
        select(Notification.skipped_at).where(Notification.user_id == priya.user_id)
    )
    # Its send finished, without an email.
    assert skipped is not None
    assert with_subject(postmark, ENDING) == []
    assert await notices(client, priya) == ["ending_soon"]


async def test_a_first_bid_in_the_last_minute_sends_at_once(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    people: People,
    lot: int,
    postmark: Postmark,
) -> None:
    sam = await people("Sam Okafor")
    await ending_in(db, lot, timedelta(seconds=50))
    jobs = await bid_jobs(sam, lot, 4_500_00)
    # The bid itself asked for the send; no sweep has run.
    assert jobs == [await ending_soon_job(db, sam)]
    await run_tasks(sessions, *jobs)
    assert with_subject(postmark, ENDING) == [await email_of(db, sam)]
    assert await notices(client, sam) == ["ending_soon"]


async def test_a_watch_then_a_bid_then_the_sweep_is_still_one(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    people: People,
    lot: int,
    postmark: Postmark,
) -> None:
    priya = await people("Priya Raman")
    await ending_in(db, lot, timedelta(minutes=20))
    jobs = await watch(client, priya, lot)
    assert jobs == [await ending_soon_job(db, priya)]
    await run_tasks(sessions, *jobs)
    # A second watch and a bid find the row there, and ask for nothing.
    assert await watch(client, priya, lot) == []
    assert await bid_jobs(priya, lot, 4_500_00) == []
    await run_tasks(sessions, sweep=True)
    assert with_subject(postmark, ENDING) == [await email_of(db, priya)]
    assert await notices(client, priya) == ["ending_soon"]
    assert await rows(db, priya) == 1


async def test_a_watch_more_than_an_hour_out_waits_for_the_sweep(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    people: People,
    lot: int,
    postmark: Postmark,
) -> None:
    priya = await people("Priya Raman")
    await ending_in(db, lot, timedelta(minutes=61))
    assert await watch(client, priya, lot) == []
    assert await rows(db, priya) == 0

    await ending_in(db, lot, timedelta(minutes=59))
    await run_tasks(sessions, sweep=True)
    assert with_subject(postmark, ENDING) == [await email_of(db, priya)]
    assert await rows(db, priya) == 1


async def test_a_watch_on_an_ended_lot_sends_nothing(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    people: People,
    lot: int,
    postmark: Postmark,
) -> None:
    priya = await people("Priya Raman")
    await ending_in(db, lot, timedelta(minutes=-1))
    assert await watch(client, priya, lot) == []
    await run_tasks(sessions, sweep=True)
    assert await rows(db, priya) == 0
    assert with_subject(postmark, ENDING) == []
    assert await notices(client, priya) == []
