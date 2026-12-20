"""Many bids at once (REQ-3 AC13, REQ-4 AC2, REQ-16 AC2 and AC5, REQ-17 AC1)."""

import asyncio
import random
import re
import time
from datetime import timedelta
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.price import Maximum, standing
from app.db.models import Auction, Bid
from app.log import entries
from tests.auctions.test_bidding import (
    ENDED,
    TOO_FAST,
    Bidder,
    People,
    add_lot,
    assert_refused,
    auction_row,
    bids,
    lot,
    people,
    saved_log,
)
from tests.log.test_chain import assert_unbroken

__all__ = ["lot", "people"]

pytestmark = pytest.mark.anyio


async def test_the_same_token_at_once_places_one_bid(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    token = uuid4()
    receipts = await asyncio.gather(
        *(priya.accepted(lot, 12_000_00, token) for _ in range(5))
    )
    assert all(receipt == receipts[0] for receipt in receipts)
    assert len(await bids(db, lot)) == 1
    assert len(await saved_log(db, lot)) == 2


async def test_bids_on_several_lots_at_once_share_one_limit(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya, theo = await people("Priya Raman"), await people("Theo Lind")
    # One bid on each of 25 lots, so no lot's own lock puts them in order.
    lots = [lot, *[await add_lot(db, theo.user_id) for _ in range(24)]]
    answers = await asyncio.gather(*(priya.bid(each, 12_000_00) for each in lots))
    refused = [answer for answer in answers if answer.status_code != 201]
    assert len(refused) == 5
    for answer in refused:
        assert_refused(answer, 429, "too_many_bids", TOO_FAST)
    await db.rollback()
    assert await db.scalar(select(func.count()).select_from(Bid)) == 20


async def test_a_bid_that_waits_past_the_end_is_refused(
    people: People, db: AsyncSession, lot: int
) -> None:
    """The clock is read once the auction is locked, not when the request arrives."""
    priya = await people("Priya Raman")
    await db.execute(
        update(Auction).values(ends_at=func.clock_timestamp() + timedelta(seconds=1))
    )
    await db.commit()
    await db.execute(select(Auction.id).with_for_update())
    waiting = asyncio.create_task(priya.bid(lot, 12_000_00))
    await asyncio.sleep(1.2)
    assert not waiting.done()
    await db.commit()
    assert_refused(await waiting, 409, "auction_ended", ENDED)
    assert await bids(db, lot) == []


async def test_100_bids_from_20_accounts_at_once(
    people: People,
    db: AsyncSession,
    lot: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Also prints how long the log's check of the auction's lock takes (BUG-58). See it with
    `pytest -s`."""
    lock_held, checks = entries._lock_held, []

    async def timed(db: AsyncSession, auction_id: int) -> bool:
        started = time.perf_counter()
        held = await lock_held(db, auction_id)
        checks.append(time.perf_counter() - started)
        return held

    monkeypatch.setattr(entries, "_lock_held", timed)
    dice = random.Random(24)  # noqa: S311
    bidders = [await people(f"Bidder {number}") for number in range(1, 21)]

    async def place(bidder: Bidder, maximum: int) -> dict[str, Any]:
        """Bids until it is accepted, as someone does when the price has passed their maximum."""
        while (answer := await bidder.bid(lot, maximum)).status_code != 201:
            message = answer.json()["message"]
            found = re.fullmatch(r"Enter \$([\d,]+)(\.\d\d)? to \$1,000,000\.", message)
            assert found, message
            lowest = int(found[1].replace(",", "")) * 100
            maximum = lowest + dice.randrange(100, 2_000_00)
        receipt: dict[str, Any] = answer.json()
        return receipt

    started = time.perf_counter()
    receipts = await asyncio.gather(
        *(
            place(bidder, dice.randrange(10_000_00, 500_000_00))
            for bidder in bidders
            for _ in range(5)
        )
    )
    took = time.perf_counter() - started

    placed = await bids(db, lot)
    assert len(placed) == 100
    log = await saved_log(db, lot)
    assert_unbroken(log)
    assert [entry.kind for entry in log] == ["opened"] + ["bid"] * 100
    assert {bid.bidder_number for bid in placed} == set(range(1, 21))
    maximums: list[Maximum] = []
    for bid, receipt in zip(
        placed, sorted(receipts, key=lambda each: each["bid_number"]), strict=True
    ):
        maximums.append(Maximum(bid.bidder_number, bid.maximum_cents))
        now = standing(maximums, 10_000_00)
        assert (
            receipt["bid_number"],
            receipt["receipt_code"],
            receipt["maximum_cents"],
            receipt["price_cents"],
            receipt["is_leading"],
        ) == (
            bid.sequence,
            bid.receipt_code,
            bid.maximum_cents,
            now.price_cents,
            now.leader == bid.bidder_number,
        )
    auction = await auction_row(db, lot)
    assert (auction.bid_count, auction.current_price_cents) == (100, now.price_cents)
    highest = max(placed, key=lambda bid: bid.maximum_cents)
    assert (auction.leading_bid_id, highest.bidder_number) == (highest.id, now.leader)

    assert len(checks) == 100
    checks.sort()
    print(
        f"\n100 bids in {took:.2f} s. The lock check: median {checks[50] * 1000:.2f} ms,"
        f" 95th percentile {checks[95] * 1000:.2f} ms, {sum(checks) / took:.0%} of the time."
    )
