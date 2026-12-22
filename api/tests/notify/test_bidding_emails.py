"""Outbid and ending-soon emails (REQ-7 AC2 to AC4, REQ-3; docs/mockup.html#m-outbid, #m-ending)."""

from datetime import timedelta
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from httpx import AsyncClient
from procrastinate.testing import InMemoryConnector
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks
from app.auctions import bidding
from app.db.models import Auction, Listing, Notification, User, Watch
from app.jobs import Job
from app.notify import due as notify_due
from tests.auctions.test_bidding import Bidder, People, add_lot, look_again
from tests.notify.conftest import Postmark
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

TITLE = "Eames lounge chair and ottoman"
LOT = 1268
ZONE = ZoneInfo("America/New_York")
OUTBID = f"You’ve been outbid on {TITLE}"
ENDING = f"{TITLE} ends within 1 hour"


@pytest.fixture
def people(client: AsyncClient, db: AsyncSession) -> People:
    return People(client, db)


@pytest.fixture
async def lot(people: People, db: AsyncSession) -> int:
    """Theo's live auction of lot 1268, starting at $4,000, with no bids."""
    auction_id = await add_lot(db, (await people("Theo Lind")).user_id, 4_000_00)
    listing_id = await db.scalar(
        select(Auction.listing_id).where(Auction.id == auction_id)
    )
    await db.execute(
        update(Listing)
        .where(Listing.id == listing_id)
        .values(title=TITLE, lot_number=LOT)
    )
    await db.commit()
    return auction_id


async def bid(
    sessions: Sessions, bidder: Bidder, auction_id: int, maximum_cents: int
) -> dict[str, Any]:
    """Bids as the form does, then runs whatever the API queued."""
    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue):
        receipt = await bidder.accepted(auction_id, maximum_cents)
    jobs = [Job(job["task_name"], job["args"]) for job in queue.jobs.values()]
    await run_tasks(sessions, *jobs)
    return receipt


async def email_of(db: AsyncSession, bidder: Bidder) -> str:
    await look_again(db)
    email = await db.scalar(select(User.email).where(User.id == bidder.user_id))
    assert email
    return email


def to(postmark: Postmark, address: str, subject: str) -> list[dict[str, Any]]:
    return [
        message
        for message in postmark.messages
        if message["To"] == address and message["Subject"] == subject
    ]


def with_subject(postmark: Postmark, subject: str) -> list[str]:
    return sorted(m["To"] for m in postmark.messages if m["Subject"] == subject)


async def ends(db: AsyncSession, auction_id: int) -> str:
    await look_again(db)
    ends_at = await db.scalar(select(Auction.ends_at).where(Auction.id == auction_id))
    assert ends_at
    return f"{ends_at.astimezone(ZONE):%b %-d, %-I:%M %p %Z}"


async def turn_off(db: AsyncSession, bidder: Bidder, kind: str) -> None:
    await db.execute(
        update(User).where(User.id == bidder.user_id).values(emails_off=[kind])
    )
    await db.commit()


async def ending_in(db: AsyncSession, auction_id: int, left: timedelta) -> None:
    await db.execute(
        update(Auction)
        .where(Auction.id == auction_id)
        .values(ends_at=func.date_trunc("milliseconds", func.clock_timestamp() + left))
    )
    await db.commit()


async def watch(db: AsyncSession, bidder: Bidder, auction_id: int) -> None:
    db.add(Watch(user_id=bidder.user_id, auction_id=auction_id))
    await db.commit()


# Outbid


async def test_the_passed_bidder_gets_one_email_with_the_amounts(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya, sam = await people("Priya Raman"), await people("Sam Okafor")
    await bid(sessions, priya, lot, 4_800_00)
    receipt = await bid(sessions, sam, lot, 5_000_00)
    assert receipt["price_cents"] == 4_825_00

    priya_email = await email_of(db, priya)
    (message,) = postmark.messages
    assert (message["To"], message["Subject"]) == (priya_email, OUTBID)
    text = message["TextBody"]
    end = await ends(db, lot)
    assert f"{TITLE} is now at $4,825. Your maximum was $4,800. It ends {end}." in text
    assert "Raise bid: http" in text and f"/lots/{LOT}" in text
    assert "Turn off outbid emails: http" in text and "/settings" in text
    assert f"/lots/{LOT}" in message["HtmlBody"]
    assert "/settings" in message["HtmlBody"]

    # The sweep sends nothing more.
    await run_tasks(sessions, sweep=True)
    assert len(postmark.messages) == 1


async def test_each_time_a_bidder_is_passed_is_one_email(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya, sam = await people("Priya Raman"), await people("Sam Okafor")
    await bid(sessions, priya, lot, 4_800_00)
    await bid(sessions, sam, lot, 5_000_00)
    await bid(sessions, priya, lot, 6_000_00)
    await bid(sessions, sam, lot, 7_000_00)
    await run_tasks(sessions, sweep=True)

    got = to(postmark, await email_of(db, priya), OUTBID)
    assert len(got) == 2
    assert "Your maximum was $4,800." in got[0]["TextBody"]
    assert "Your maximum was $6,000." in got[1]["TextBody"]
    # Sam was passed once, when Priya raised.
    assert len(to(postmark, await email_of(db, sam), OUTBID)) == 1


async def test_a_bid_outbid_at_once_sends_no_email(
    sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya, sam = await people("Priya Raman"), await people("Sam Okafor")
    await bid(sessions, priya, lot, 6_000_00)
    receipt = await bid(sessions, sam, lot, 5_000_00)
    # The receipt already says so.
    assert receipt["is_leading"] is False
    await run_tasks(sessions, sweep=True)
    assert postmark.messages == []


async def test_a_bid_whose_transaction_fails_sends_no_email(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya, sam = await people("Priya Raman"), await people("Sam Okafor")
    await bid(sessions, priya, lot, 4_800_00)
    async with sessions() as other:
        receipt = await bidding.place(other, lot, sam.user_id, 5_000_00, uuid4())
        assert receipt.is_leading
        await other.rollback()
    await run_tasks(sessions, sweep=True)
    assert postmark.messages == []
    await look_again(db)
    assert (await db.scalars(select(Notification))).all() == []


async def test_no_outbid_email_when_it_is_turned_off(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya, sam = await people("Priya Raman"), await people("Sam Okafor")
    await turn_off(db, priya, "outbid")
    await bid(sessions, priya, lot, 4_800_00)
    await bid(sessions, sam, lot, 5_000_00)
    await run_tasks(sessions, sweep=True)
    assert postmark.messages == []


# Ending soon


async def test_ending_soon_goes_at_60_minutes_once_to_each_watcher_and_bidder(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya, sam = await people("Priya Raman"), await people("Sam Okafor")
    ana = await people("Ana Weiss")
    await bid(sessions, priya, lot, 6_000_00)
    await bid(sessions, sam, lot, 5_000_00)
    await watch(db, ana, lot)

    await ending_in(db, lot, timedelta(minutes=61))
    await run_tasks(sessions, sweep=True)
    assert with_subject(postmark, ENDING) == []

    await ending_in(db, lot, timedelta(minutes=60))
    await run_tasks(sessions, sweep=True)
    await run_tasks(sessions, sweep=True)
    expected = sorted([await email_of(db, b) for b in (priya, sam, ana)])
    assert with_subject(postmark, ENDING) == expected

    (message,) = to(postmark, expected[0], ENDING)
    text = message["TextBody"]
    end = await ends(db, lot)
    assert f"{TITLE} is at $5,025 and ends {end}. A late bid can extend it." in text
    assert "View lot: http" in text and f"/lots/{LOT}" in text
    assert "Turn off ending-soon emails: http" in text and "/settings" in text
    # Theo, the seller, gets none.
    assert await email_of(db, await people("Theo Lind")) not in expected


async def test_a_watcher_who_bid_gets_one_ending_soon_email(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya = await people("Priya Raman")
    await bid(sessions, priya, lot, 6_000_00)
    await watch(db, priya, lot)
    await ending_in(db, lot, timedelta(minutes=30))
    await run_tasks(sessions, sweep=True)
    assert with_subject(postmark, ENDING) == [await email_of(db, priya)]


async def test_a_late_bid_that_extends_sends_no_second_ending_soon_email(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya, sam = await people("Priya Raman"), await people("Sam Okafor")
    await bid(sessions, priya, lot, 4_800_00)
    await bid(sessions, sam, lot, 4_500_00)
    await ending_in(db, lot, timedelta(minutes=50))
    await run_tasks(sessions, sweep=True)
    both = sorted([await email_of(db, priya), await email_of(db, sam)])
    assert with_subject(postmark, ENDING) == both

    await ending_in(db, lot, timedelta(seconds=30))
    receipt = await bid(sessions, sam, lot, 6_000_00)
    assert receipt["extended"] is True
    await run_tasks(sessions, sweep=True)
    assert with_subject(postmark, ENDING) == both


async def test_no_ending_soon_email_after_the_close(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya, sam = await people("Priya Raman"), await people("Sam Okafor")
    await bid(sessions, priya, lot, 4_800_00)
    await ending_in(db, lot, timedelta(minutes=-1))
    # The worker was down for the last hour, and comes back after the end.
    await run_tasks(sessions, sweep=True)
    assert with_subject(postmark, ENDING) == []

    # Rows written in time, whose sends were lost until after the end, are never sent.
    await watch(db, sam, lot)
    await ending_in(db, lot, timedelta(minutes=10))
    async with sessions() as other:
        await notify_due.due(other)
    await ending_in(db, lot, timedelta(minutes=-1))
    await run_tasks(sessions, sweep=True)
    assert with_subject(postmark, ENDING) == []


async def test_no_ending_soon_email_when_it_is_turned_off(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya, sam = await people("Priya Raman"), await people("Sam Okafor")
    await bid(sessions, priya, lot, 6_000_00)
    await watch(db, sam, lot)
    await turn_off(db, priya, "ending_soon")
    await turn_off(db, sam, "ending_soon")
    await ending_in(db, lot, timedelta(minutes=30))
    await run_tasks(sessions, sweep=True)
    assert with_subject(postmark, ENDING) == []
