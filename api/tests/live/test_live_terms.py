"""The live message's increment and start, and a scheduled lot's new terms (STR-82: BUG-190,
BUG-128; REQ-5 AC1, REQ-3 AC2, REQ-2 AC2)."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import scheduling
from app.db.models import Listing, User
from tests.listings.test_editing import (
    HAS_BID,
    LOCKED,
    Editor,
    assert_refused,
    auction_of,
    bid_on,
    listed,
)
from tests.listings.test_editing import now as db_time
from tests.live import test_live
from tests.live.test_live import bid, same, state_of, watching
from tests.support.accounts import add_user
from tests.support.servers import port

pytestmark = pytest.mark.anyio

# The live tests' own fixtures: an API copy in this process, and six accounts.
copy = test_live.copy
people = test_live.people

# Longer than the hub's 200 ms gap between a change and its message.
AFTER_ANY_MESSAGE = 0.6


async def lot_at(db: AsyncSession, seller: User, number: int, price_cents: int) -> int:
    """A live lot with this starting price and no bids. Returns its auction's ID."""
    listing = Listing(
        seller_id=seller.id,
        lot_number=number,
        title=f"Lot {number}",
        description="A test lot.",
        category="Cameras",
        location="Minneapolis, MN",
        starting_price_cents=price_cents,
        length_days=3,
        status="published",
        published_at=func.now(),
    )
    db.add(listing)
    await db.flush()
    auction = await scheduling.schedule(db, listing)
    await db.commit()
    return auction.id


def at(message: dict[str, Any], name: str) -> datetime:
    return datetime.fromisoformat(message[name])


# BUG-190: the increment at the lot's price


async def test_a_lot_at_128_500_carries_its_500_increment(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await lot_at(db, people["Theo Lind"], 1308, 128_500_00)
    async with watching(port(4)) as viewer:
        await viewer.follow(1308)
        message = await viewer.next()
    assert message["increment_cents"] == 500_00
    assert (message["price_cents"], message["bid_count"], message["status"]) == (
        128_500_00,
        0,
        "live",
    )
    same(message, await state_of(db, auction))


async def test_a_bid_from_995_past_1000_raises_the_increment_to_25(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await lot_at(db, people["Theo Lind"], 2001, 995_00)
    async with watching(port(4), 2001) as viewer:
        # The first bid keeps the starting price.
        await bid(db, auction, people["Priya Raman"], 1_000_00)
        first = await viewer.next()
        assert (first["price_cents"], first["increment_cents"]) == (995_00, 10_00)
        # The lowest next maximum, $1,005, passes $1,000 and takes the price past it.
        await bid(db, auction, people["Sam Ortiz"], 1_005_00)
        second = await viewer.next()
        assert (second["price_cents"], second["increment_cents"]) == (1_005_00, 25_00)
        same(second, await state_of(db, auction))


async def test_a_leaders_raise_from_995_to_1000_raises_the_increment_to_25(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    # The founder's case (docs/prd.md, "Leader's raise"): Priya leads at $995 over Sam's $990, so
    # the price is $995. Her raise to $1,200 lets it move to a full increment over $990: $1,000.
    auction = await lot_at(db, people["Theo Lind"], 2001, 985_00)
    async with watching(port(4), 2001) as viewer:
        await bid(db, auction, people["Sam Ortiz"], 990_00)
        await viewer.next()
        await bid(db, auction, people["Priya Raman"], 995_00)
        before = await viewer.next()
        assert (before["price_cents"], before["increment_cents"]) == (995_00, 10_00)
        await bid(db, auction, people["Priya Raman"], 1_200_00)
        after = await viewer.next()
        assert (after["price_cents"], after["increment_cents"]) == (1_000_00, 25_00)
        same(after, await state_of(db, auction))


async def test_a_bid_inside_one_band_keeps_the_increment(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await lot_at(db, people["Theo Lind"], 2001, 10_000_00)
    async with watching(port(4), 2001) as viewer:
        await bid(db, auction, people["Priya Raman"], 12_000_00)
        first = await viewer.next()
        await bid(db, auction, people["Sam Ortiz"], 11_000_00)
        second = await viewer.next()
    assert first["increment_cents"] == second["increment_cents"] == 100_00
    # Only the price and the count moved.
    assert {name for name in first if first[name] != second[name]} == {
        "price_cents",
        "bid_count",
    }


# BUG-128: a scheduled lot's new start, price and length


async def scheduled(client: AsyncClient, db: AsyncSession) -> Editor:
    return await listed(client, db, starts_in=timedelta(days=2))


async def test_a_new_start_and_price_reach_an_open_page_at_once(
    copy: FastAPI, client: AsyncClient, db: AsyncSession
) -> None:
    editor = await scheduled(client, db)
    start = (await db_time(db) + timedelta(days=3)).replace(microsecond=0)
    async with watching(port(4), editor.lot_number) as viewer:
        await editor.saved(starts_at=start.isoformat(), starting_price_cents=95_000)
        message = await viewer.next()
        assert message["status"] == "scheduled"
        assert message["price_cents"] == 95_000
        assert message["increment_cents"] == 10_00
        assert at(message, "starts_at") == start
        assert at(message, "ends_at") - start == timedelta(days=3)
        same(message, await state_of(db, (await auction_of(db, editor)).id))
        await viewer.nothing_for(AFTER_ANY_MESSAGE)


async def test_a_new_length_alone_sends_one_message_with_the_new_end(
    copy: FastAPI, client: AsyncClient, db: AsyncSession
) -> None:
    editor = await scheduled(client, db)
    before = await auction_of(db, editor)
    async with watching(port(4), editor.lot_number) as viewer:
        await editor.saved(length_days=7)
        got = [message for _, message in await viewer.all_for(1)]
    assert len(got) == 1
    (message,) = got
    assert at(message, "starts_at") == before.starts_at
    assert at(message, "ends_at") == before.starts_at + timedelta(days=7)


async def test_a_refused_edit_sends_nothing(
    copy: FastAPI, client: AsyncClient, db: AsyncSession
) -> None:
    # A live lot with no bids refuses new terms.
    live = await listed(client, db, name="Noa Pike")
    later = (await db_time(db) + timedelta(days=1)).isoformat()
    async with watching(port(4), live.lot_number) as viewer:
        assert_refused(await live.save(starts_at=later), 409, "terms_locked", LOCKED)
        # The answer comes after the rollback; a message would come within the gap.
        await viewer.nothing_for(AFTER_ANY_MESSAGE)

    # After the first bid, any change is refused.
    editor = await listed(client, db, name="Theo Lind")
    form = await editor.form()
    assert (await bid_on(client, db, editor)).status_code == 201
    auction = await auction_of(db, editor)
    async with watching(port(4), editor.lot_number) as viewer:
        assert_refused(
            await editor.save(form, title="Leica M6"), 409, "listing_has_bid", HAS_BID
        )
        await viewer.nothing_for(AFTER_ANY_MESSAGE)
        # It was listening all along.
        await bid(db, auction.id, await add_user(db, "Sam Ortiz"), 5_000_00)
        assert (await viewer.next())["bid_count"] == 2
    title = await db.scalar(
        select(Listing.title).where(Listing.id == editor.listing_id)
    )
    assert title == "Leica M6 Classic"
