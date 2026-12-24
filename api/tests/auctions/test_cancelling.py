"""A seller cancelling a listing before its first bid (REQ-2 AC2, AC7; REQ-10 AC1, AC13)."""

import asyncio
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import cancelling, opening
from app.db.models import Auction, LogEntry
from tests.auctions.test_bidding import bidder_for
from tests.listings.test_editing import (
    HAS_BID,
    NOT_FOUND,
    Editor,
    Sessions,
    assert_refused,
    auction_of,
    bid_on,
    listed,
    sessions,
)
from tests.support.accounts import add_user
from tests.support.rows import every_row

# The test database's sessions, for the worker's own transactions.
__all__ = ["sessions"]

pytestmark = pytest.mark.anyio

ENDED = (409, "auction_ended", "This auction has ended.")
CANCELLED = (409, "auction_cancelled", "This auction was cancelled.")


def cancel(editor: Editor, headers: dict[str, str] | None = None) -> Any:
    return editor.seller.client.post(
        f"{editor.path}/cancel", headers=headers or editor.seller.headers
    )


async def cancelled(editor: Editor) -> None:
    response: Response = await cancel(editor)
    assert response.status_code == 204, response.text


async def log_of(db: AsyncSession, auction_id: int) -> list[LogEntry]:
    await db.rollback()
    db.expire_all()
    return list(
        await db.scalars(
            select(LogEntry)
            .where(LogEntry.auction_id == auction_id)
            .order_by(LogEntry.sequence)
        )
    )


async def lot_numbers(client: AsyncClient, show: str) -> list[int]:
    response = await client.get("/api/lots", params={"show": show})
    assert response.status_code == 200, response.text
    return [lot["lot_number"] for lot in response.json()["lots"]]


async def mine(editor: Editor) -> dict[str, Any]:
    response = await editor.seller.client.get(
        "/api/my-listings", headers=editor.seller.headers
    )
    assert response.status_code == 200, response.text
    found: dict[str, Any] = next(
        row for row in response.json()["listings"] if row["id"] == editor.listing_id
    )
    return found


async def test_a_live_listing_with_no_bids_is_cancelled_everywhere(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    assert editor.lot_number in await lot_numbers(client, "live")

    await cancelled(editor)

    auction = await auction_of(db, editor)
    auction_id = auction.id
    assert auction.status == "cancelled"
    # The lot keeps its page, marked Cancelled.
    lot = await client.get(f"/api/lots/{editor.lot_number}")
    assert lot.status_code == 200, lot.text
    assert lot.json()["status"] == "cancelled"
    shown = await mine(editor)
    assert shown["status"] == "cancelled"
    assert shown["can_change"] is False
    assert editor.lot_number not in await lot_numbers(client, "live")
    assert editor.lot_number not in await lot_numbers(client, "scheduled")
    assert editor.lot_number in await lot_numbers(client, "closed")
    # The log ends with one cancelled entry, which the public log shows too.
    kinds = [entry.kind for entry in await log_of(db, auction_id)]
    assert kinds == ["opened", "cancelled"]
    public = await client.get(f"/api/auctions/{auction_id}/log")
    assert public.status_code == 200, public.text
    assert public.json()["entries"][0]["kind"] == "cancelled"
    assert public.json()["entries"][0]["data"]["by"] == "seller"
    # Nobody can bid.
    assert_refused(await bid_on(client, db, editor), *CANCELLED)


async def test_a_scheduled_listing_is_cancelled_and_never_opens(
    client: AsyncClient, db: AsyncSession, sessions: Sessions
) -> None:
    editor = await listed(client, db, starts_in=timedelta(hours=1))
    assert editor.lot_number in await lot_numbers(client, "scheduled")

    await cancelled(editor)

    auction_id = (await auction_of(db, editor)).id
    # Its start passes, and the worker looks for auctions to open.
    await db.execute(
        update(Auction)
        .where(Auction.id == auction_id)
        .values(starts_at=Auction.starts_at - timedelta(hours=2))
    )
    await db.commit()
    await opening.open_due(sessions)

    auction = await auction_of(db, editor)
    assert auction.status == "cancelled"
    assert [entry.kind for entry in await log_of(db, auction_id)] == ["cancelled"]
    assert editor.lot_number not in await lot_numbers(client, "scheduled")
    assert editor.lot_number not in await lot_numbers(client, "live")
    assert (await mine(editor))["status"] == "cancelled"


async def test_keeping_the_listing_changes_nothing(
    client: AsyncClient, db: AsyncSession
) -> None:
    """**Keep listing** sends nothing, so a listing that is not cancelled stays as it was."""
    editor = await listed(client, db)
    before = await every_row(db)
    assert (await mine(editor))["can_change"] is True
    assert await every_row(db) == before


async def test_a_listing_with_a_bid_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    assert (await bid_on(client, db, editor)).status_code == 201
    before = await every_row(db)

    assert_refused(await cancel(editor), 409, "listing_has_bid", HAS_BID)

    assert await every_row(db) == before


@pytest.mark.parametrize("first", ["bid", "cancel"])
async def test_a_bid_and_a_cancel_at_the_same_moment(
    client: AsyncClient, db: AsyncSession, first: str
) -> None:
    """Whichever takes the auction's lock first wins, and the other is refused."""
    editor = await listed(client, db)
    priya = await bidder_for(client, db, await add_user(db, "Priya Raman"))
    auction_id = (await auction_of(db, editor)).id
    # Both wait for the test's lock, in the order they arrive.
    await db.execute(
        select(Auction.id).where(Auction.id == auction_id).with_for_update()
    )
    starts = {
        "bid": lambda: priya.bid(auction_id, 250_000),
        "cancel": lambda: cancel(editor),
    }
    order = [first, *(name for name in starts if name != first)]
    tasks = {}
    for name in order:
        tasks[name] = asyncio.create_task(starts[name]())
        await asyncio.sleep(0.5)
    assert not any(task.done() for task in tasks.values())
    await db.commit()
    bid, cancel_answer = await tasks["bid"], await tasks["cancel"]

    kinds = [entry.kind for entry in await log_of(db, auction_id)]
    auction = await auction_of(db, editor)
    if first == "bid":
        assert bid.status_code == 201, bid.text
        assert_refused(cancel_answer, 409, "listing_has_bid", HAS_BID)
        assert auction.status == "live"
        assert kinds == ["opened", "bid"]
    else:
        assert cancel_answer.status_code == 204, cancel_answer.text
        assert_refused(bid, *CANCELLED)
        assert auction.status == "cancelled"
        assert auction.bid_count == 0
        assert kinds == ["opened", "cancelled"]


async def test_cancelling_twice_gives_one_entry_and_the_same_answer(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    await cancelled(editor)
    after_first = await every_row(db)

    await cancelled(editor)

    assert await every_row(db) == after_first
    auction_id = (await auction_of(db, editor)).id
    kinds = [entry.kind for entry in await log_of(db, auction_id)]
    assert kinds.count("cancelled") == 1


async def test_two_cancels_at_the_same_moment_give_one_entry(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    answers = await asyncio.gather(cancel(editor), cancel(editor))
    assert [answer.status_code for answer in answers] == [204, 204]
    auction_id = (await auction_of(db, editor)).id
    kinds = [entry.kind for entry in await log_of(db, auction_id)]
    assert kinds == ["opened", "cancelled"]


async def test_a_cancelled_listing_cannot_be_edited(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    form = await editor.form()
    await cancelled(editor)
    before = await every_row(db)

    assert_refused(await editor.save(form, title="Leica M6, again"), *ENDED)

    assert await every_row(db) == before
    assert (await editor.read())["status"] == "cancelled"


async def test_another_seller_cannot_cancel_it(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    other = await listed(client, db, name="Mara Quist")
    before = await every_row(db)

    answer = await cancel(editor, headers=other.seller.headers)

    assert (answer.status_code, answer.json()) == NOT_FOUND
    assert await every_row(db) == before


async def test_a_closed_listing_cannot_be_cancelled(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    auction_id = (await auction_of(db, editor)).id
    await db.execute(
        update(Auction).where(Auction.id == auction_id).values(status="unsold")
    )
    await db.commit()
    before = await every_row(db)

    assert_refused(await cancel(editor), *ENDED)

    assert await every_row(db) == before


async def test_an_admin_removal_cancels_after_bids_and_keeps_its_reason_out_of_the_log(
    client: AsyncClient, db: AsyncSession, sessions: Sessions
) -> None:
    """STR-48 calls `cancelling.cancel` with a reason. The first bid does not stop it, and the
    public log entry holds no reason (REQ-11 AC4, D-22)."""
    editor = await listed(client, db)
    assert (await bid_on(client, db, editor)).status_code == 201
    auction_id = (await auction_of(db, editor)).id

    async with sessions.begin() as worker:
        await cancelling.cancel(worker, auction_id, reason="The maker isn't confirmed.")

    assert (await auction_of(db, editor)).status == "cancelled"
    last = (await log_of(db, auction_id))[-1]
    assert last.kind == "cancelled"
    assert last.data["by"] == "admin"
    assert "reason" not in last.data
