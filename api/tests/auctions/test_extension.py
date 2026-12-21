"""Late bids extend the auction (REQ-4 AC1 and AC2, REQ-10 AC1)."""

import time
from datetime import datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import bidding, extension
from app.auctions.clock import in_ms, sample_time
from app.db.models import Auction, LogEntry
from tests.auctions.test_bidding import (
    ENDED,
    People,
    assert_out_of_range,
    assert_refused,
    auction_row,
    bids,
    lot,
    people,
    saved_log,
)
from tests.log.test_chain import assert_unbroken
from tests.support.rows import every_row

__all__ = ["lot", "people"]

pytestmark = pytest.mark.anyio

TWO_MINUTES = timedelta(minutes=2)


async def ends_in(db: AsyncSession, auction_id: int, left: timedelta) -> datetime:
    """Moves the auction's end to `left` from now, by the database clock. Returns the new end."""
    end = func.date_trunc("milliseconds", func.clock_timestamp() + left)
    await db.execute(
        update(Auction).where(Auction.id == auction_id).values(ends_at=end)
    )
    await db.commit()
    return (await auction_row(db, auction_id)).ends_at


async def extended_entries(db: AsyncSession, auction_id: int) -> list[LogEntry]:
    return [e for e in await saved_log(db, auction_id) if e.kind == "extended"]


def ends_at(receipt: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(receipt["ends_at"])


# The rule itself


def test_the_new_end_is_two_minutes_after_a_bid_in_the_last_two_minutes() -> None:
    end = datetime.fromisoformat("2026-12-21T19:17:00+00:00")
    now = end - timedelta(minutes=1)
    assert extension.new_end(now, end) == now + TWO_MINUTES


def test_exactly_two_minutes_left_never_moves_the_end_earlier() -> None:
    end = datetime.fromisoformat("2026-12-21T19:17:00+00:00")
    moved = extension.new_end(end - TWO_MINUTES, end)
    assert moved is None or moved >= end


def test_the_rule_leaves_the_end_alone_with_two_minutes_and_one_second_left() -> None:
    end = datetime.fromisoformat("2026-12-21T19:17:00+00:00")
    assert extension.new_end(end - TWO_MINUTES - timedelta(seconds=1), end) is None


# Bids through the API


async def test_a_bid_with_one_minute_left_ends_two_minutes_after_it(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    await ends_in(db, lot, timedelta(minutes=1))
    receipt = await priya.accepted(lot, 12_000_00)

    (bid,) = await bids(db, lot)
    assert receipt["extended"] is True
    assert ends_at(receipt) == bid.accepted_at + TWO_MINUTES
    assert (await auction_row(db, lot)).ends_at == bid.accepted_at + TWO_MINUTES

    log = await saved_log(db, lot)
    assert [entry.kind for entry in log] == ["opened", "bid", "extended"]
    assert log[-1].data == {"bid": 1, "ends": in_ms(bid.accepted_at + TWO_MINUTES)}
    assert_unbroken(log)


async def test_exactly_two_minutes_left_leaves_the_end_or_moves_it_later(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    end = await ends_in(db, lot, timedelta(minutes=10))
    with sample_time(end - TWO_MINUTES):
        receipt = await bidding.place(db, lot, priya.user_id, 12_000_00, uuid4())
        await db.commit()

    assert receipt.ends_at >= end
    assert (await auction_row(db, lot)).ends_at >= end
    for entry in await extended_entries(db, lot):
        assert entry.data["ends"] >= in_ms(end)


async def test_two_minutes_and_one_second_left_changes_nothing(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    end = await ends_in(db, lot, timedelta(minutes=10))
    with sample_time(end - TWO_MINUTES - timedelta(seconds=1)):
        receipt = await bidding.place(db, lot, priya.user_id, 12_000_00, uuid4())
        await db.commit()

    assert (receipt.extended, receipt.ends_at) == (False, end)
    assert (await auction_row(db, lot)).ends_at == end
    assert await extended_entries(db, lot) == []


async def test_three_late_bids_extend_three_times_each_from_its_own_bid(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya, dana = await people("Priya Raman"), await people("Dana Whitfield")
    await ends_in(db, lot, timedelta(seconds=30))
    receipts = [
        await priya.accepted(lot, 12_000_00),
        await dana.accepted(lot, 14_000_00),
        await priya.accepted(lot, 16_000_00),
    ]

    accepted = await bids(db, lot)
    assert [r["extended"] for r in receipts] == [True, True, True]
    assert [ends_at(r) for r in receipts] == [
        bid.accepted_at + TWO_MINUTES for bid in accepted
    ]
    log = await saved_log(db, lot)
    assert [entry.kind for entry in log] == ["opened"] + ["bid", "extended"] * 3
    assert [entry.data for entry in log if entry.kind == "extended"] == [
        {"bid": bid.sequence, "ends": in_ms(bid.accepted_at + TWO_MINUTES)}
        for bid in accepted
    ]
    assert (await auction_row(db, lot)).ends_at == accepted[
        -1
    ].accepted_at + TWO_MINUTES
    assert_unbroken(log)


async def test_the_leaders_raise_in_the_last_two_minutes_extends_too(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    first = await priya.accepted(lot, 12_000_00)
    assert first["extended"] is False
    await ends_in(db, lot, timedelta(minutes=1))
    raised = await priya.accepted(lot, 15_000_00)

    _, raise_bid = await bids(db, lot)
    assert raised["is_leading"] is True
    assert raised["extended"] is True
    assert ends_at(raised) == raise_bid.accepted_at + TWO_MINUTES
    assert [e.data["bid"] for e in await extended_entries(db, lot)] == [2]


async def test_a_refused_bid_in_the_last_two_minutes_extends_nothing(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    await ends_in(db, lot, timedelta(minutes=1))
    before = await every_row(db)
    assert_out_of_range(await priya.bid(lot, 5_000_00), "$10,000")
    assert await every_row(db) == before


async def test_a_bid_after_the_end_is_refused_and_extends_nothing(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    await ends_in(db, lot, timedelta(seconds=-1))
    before = await every_row(db)
    assert_refused(await priya.bid(lot, 12_000_00), 409, "auction_ended", ENDED)
    assert await every_row(db) == before


async def test_the_database_clock_decides_when_the_servers_is_an_hour_out(
    people: People, db: AsyncSession, lot: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    priya = await people("Priya Raman")
    await ends_in(db, lot, timedelta(minutes=1))
    hour = 3600
    real_time, real_time_ns = time.time, time.time_ns
    monkeypatch.setattr(time, "time", lambda: real_time() + hour)
    monkeypatch.setattr(time, "time_ns", lambda: real_time_ns() + hour * 10**9)

    earliest = await db.scalar(select(func.clock_timestamp()))
    await db.rollback()
    receipt = await priya.accepted(lot, 12_000_00)
    latest = await db.scalar(select(func.clock_timestamp()))
    await db.rollback()

    assert earliest and latest
    assert receipt["extended"] is True
    new_end = ends_at(receipt)
    assert earliest + TWO_MINUTES - timedelta(milliseconds=1) <= new_end
    assert new_end <= latest + TWO_MINUTES


# Retries keep the first receipt (BUG-85)


async def test_a_retry_after_later_extensions_returns_the_first_receipt(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya, dana = await people("Priya Raman"), await people("Dana Whitfield")
    early_token, late_token = uuid4(), uuid4()
    early = await priya.accepted(lot, 12_000_00, early_token)
    await ends_in(db, lot, timedelta(minutes=1))
    late = await dana.accepted(lot, 14_000_00, late_token)
    await priya.accepted(lot, 16_000_00)
    assert late["extended"] is True

    before = await every_row(db)
    assert await priya.accepted(lot, 12_000_00, early_token) == early
    assert await dana.accepted(lot, 14_000_00, late_token) == late
    assert await every_row(db) == before
