"""Won, lost, sold and unsold emails, written in the close's own transaction (REQ-7 AC2 to AC4,
REQ-4; docs/mockup.html#m-won, #m-lost, #m-sold, #m-unsold)."""

from datetime import timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auctions import closing
from app.db.models import Auction, LogEntry, Notification, Order
from app.notify import queue
from tests.auctions.test_bidding import People, look_again
from tests.auctions.test_closing import end_now
from tests.notify.conftest import Postmark
from tests.notify.test_bidding_emails import (
    LOT,
    TITLE,
    bid,
    email_of,
    lot,
    people,
    to,
    turn_off,
)
from tests.support.rows import every_row
from tests.support.tasks import run_tasks

__all__ = ["lot", "people"]

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

ZONE = ZoneInfo("America/New_York")
WON = f"You won {TITLE}"
LOST = f"{TITLE} has ended"
SOLD = f"{TITLE} sold for $4,825"
UNSOLD = f"{TITLE} didn’t sell"
CLOSE_SUBJECTS = (WON, LOST, SOLD, UNSOLD)


def close_emails(postmark: Postmark) -> list[tuple[str, str]]:
    """Each close email sent, by its address and subject."""
    return sorted(
        (message["To"], message["Subject"])
        for message in postmark.messages
        if message["Subject"] in CLOSE_SUBJECTS
    )


async def three_bids(sessions: Sessions, people: People, lot: int) -> dict[str, str]:
    """Ana bids $4,500, Priya $4,800 and Sam $5,000 on Theo's $4,000 lot, so Sam wins at $4,825.
    Gives each person's address."""
    ana, priya = await people("Ana Weiss"), await people("Priya Raman")
    sam, theo = await people("Sam Okafor"), await people("Theo Lind")
    await bid(sessions, ana, lot, 4_500_00)
    await bid(sessions, priya, lot, 4_800_00)
    await bid(sessions, sam, lot, 5_000_00)
    return {
        "ana": await email_of(people.db, ana),
        "priya": await email_of(people.db, priya),
        "sam": await email_of(people.db, sam),
        "theo": await email_of(people.db, theo),
    }


async def pay_by(db: AsyncSession) -> str:
    await look_again(db)
    deadline = await db.scalar(select(Order.pay_by_at))
    assert deadline
    return f"{deadline.astimezone(ZONE):%b %-d, %-I:%M %p %Z}"


async def close_and_send(db: AsyncSession, sessions: Sessions, lot: int) -> None:
    await end_now(db, lot)
    await closing.close_due(sessions)
    await run_tasks(sessions, sweep=True)


def only(postmark: Postmark, address: str, subject: str) -> dict[str, Any]:
    (message,) = to(postmark, address, subject)
    return message


async def test_a_close_with_three_bidders_sends_one_won_two_lost_and_one_sold(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    who = await three_bids(sessions, people, lot)
    await close_and_send(db, sessions, lot)

    assert close_emails(postmark) == sorted(
        [
            (who["sam"], WON),
            (who["ana"], LOST),
            (who["priya"], LOST),
            (who["theo"], SOLD),
        ]
    )
    deadline = await pay_by(db)

    won = only(postmark, who["sam"], WON)["TextBody"]
    assert won.startswith("You won\n\n")
    assert (
        f"{TITLE} is yours for $4,825. Pay by {deadline}. Test mode: no real money moves."
        in won
    )
    # It opens the order (STR-43).
    order_id = await db.scalar(select(Order.id))
    assert "Pay $4,825: http" in won and f"/orders/{order_id}" in won
    # Won emails are always sent, so there is no link to turn them off.
    assert "/settings" not in won

    for loser in ("ana", "priya"):
        message = only(postmark, who[loser], LOST)
        lost = message["TextBody"]
        assert lost.startswith("You didn’t win this one\n\n")
        assert f"{TITLE} sold for $4,825. You can check the result yourself." in lost
        assert "Verify result: http" in lost and f"/lots/{LOT}" in lost
        assert "Turn off these emails: http" in lost and "/settings" in lost
        assert f"/lots/{LOT}" in message["HtmlBody"]

    sold = only(postmark, who["theo"], SOLD)["TextBody"]
    assert sold.startswith("Your item sold\n\n")
    assert (
        f"{TITLE} sold for $4,825. The buyer has until {deadline} to pay. After the $241.25"
        " fee, you’re owed $4,583.75."
    ) in sold
    assert "View order: http" in sold and f"/orders/{order_id}" in sold
    assert "/settings" not in sold

    # The sweep sends nothing more.
    sent = len(postmark.messages)
    await run_tasks(sessions, sweep=True)
    assert len(postmark.messages) == sent


async def test_a_close_with_no_bids_sends_one_unsold_email(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    theo = await email_of(db, await people("Theo Lind"))
    await close_and_send(db, sessions, lot)

    assert close_emails(postmark) == [(theo, UNSOLD)]
    message = only(postmark, theo, UNSOLD)
    text = message["TextBody"]
    assert text.startswith("No bids this time\n\n")
    assert f"{TITLE} ended with no bids." in text
    assert "See my listings: http" in text and "/my-listings" in text
    assert "Turn off unsold emails: http" in text and "/settings" in text
    assert "/my-listings" in message["HtmlBody"]


async def test_a_worker_that_was_down_at_the_end_closes_once_with_one_email_each(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    who = await three_bids(sessions, people, lot)
    # The worker was stopped at the end and has just started again.
    await end_now(db, lot, timedelta(minutes=5))
    await closing.close_due(sessions)
    await closing.close_due(sessions)
    await run_tasks(sessions, sweep=True)
    await run_tasks(sessions, sweep=True)

    await look_again(db)
    closed = await db.scalars(
        select(LogEntry).where(LogEntry.auction_id == lot, LogEntry.kind == "closed")
    )
    assert len(closed.all()) == 1
    assert close_emails(postmark) == sorted(
        [
            (who["sam"], WON),
            (who["ana"], LOST),
            (who["priya"], LOST),
            (who["theo"], SOLD),
        ]
    )


async def test_a_close_that_fails_halfway_then_succeeds_sends_one_email_each(
    db: AsyncSession,
    sessions: Sessions,
    people: People,
    lot: int,
    postmark: Postmark,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    who = await three_bids(sessions, people, lot)
    await end_now(db, lot)
    before = await every_row(db)
    real, calls = queue.add, 0

    async def fails_after_the_first(*arguments: Any, **options: Any) -> Any:
        """Writes the first email's row, then fails, the first time round."""
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("failed on purpose")
        return await real(*arguments, **options)

    monkeypatch.setattr(queue, "add", fails_after_the_first)
    with pytest.raises(ExceptionGroup):
        await closing.close_due(sessions)
    # The row written before the failure is undone with the rest of the close.
    assert await every_row(db) == before
    await run_tasks(sessions, sweep=True)
    assert close_emails(postmark) == []

    await closing.close_due(sessions)
    await run_tasks(sessions, sweep=True)
    await run_tasks(sessions, sweep=True)
    assert close_emails(postmark) == sorted(
        [
            (who["sam"], WON),
            (who["ana"], LOST),
            (who["priya"], LOST),
            (who["theo"], SOLD),
        ]
    )


async def test_a_bidder_with_five_bids_gets_one_email(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    priya, sam = await people("Priya Raman"), await people("Sam Okafor")
    for maximum in (4_100_00, 4_200_00, 4_300_00, 4_400_00, 4_500_00):
        await bid(sessions, priya, lot, maximum)
    await bid(sessions, sam, lot, 5_000_00)
    await close_and_send(db, sessions, lot)

    priya_email, sam_email = await email_of(db, priya), await email_of(db, sam)
    theo = await email_of(db, await people("Theo Lind"))
    subject = f"{TITLE} sold for $4,525"
    assert sorted(
        (m["To"], m["Subject"])
        for m in postmark.messages
        if m["Subject"] in (WON, LOST, subject)
    ) == sorted([(sam_email, WON), (priya_email, LOST), (theo, subject)])


async def test_lost_turned_off_is_not_sent_but_won_and_sold_still_are(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    who = await three_bids(sessions, people, lot)
    await turn_off(db, await people("Ana Weiss"), "lost")
    # Won and sold cannot be turned off, even if the setting somehow holds them.
    await turn_off(db, await people("Sam Okafor"), "won")
    await turn_off(db, await people("Theo Lind"), "sold")
    await close_and_send(db, sessions, lot)

    assert close_emails(postmark) == sorted(
        [(who["sam"], WON), (who["priya"], LOST), (who["theo"], SOLD)]
    )


async def test_unsold_turned_off_is_not_sent(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    await turn_off(db, await people("Theo Lind"), "unsold")
    await close_and_send(db, sessions, lot)

    assert close_emails(postmark) == []
    await look_again(db)
    (row,) = await db.scalars(select(Notification).where(Notification.kind == "unsold"))
    # Its row was written, and skipped as the setting says.
    assert row.skipped_at is not None and row.sent_at is None


async def test_a_cancelled_auction_gets_none_of_these(
    db: AsyncSession, sessions: Sessions, people: People, lot: int, postmark: Postmark
) -> None:
    await three_bids(sessions, people, lot)
    await end_now(db, lot)
    await db.execute(
        update(Auction).where(Auction.id == lot).values(status="cancelled")
    )
    await db.commit()
    await closing.close_due(sessions)
    await run_tasks(sessions, sweep=True)

    assert close_emails(postmark) == []
    await look_again(db)
    kinds = await db.scalars(
        select(Notification.kind).where(
            Notification.kind.in_(("won", "lost", "sold", "unsold"))
        )
    )
    assert kinds.all() == []
