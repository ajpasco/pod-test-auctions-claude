"""Closing auctions on time, once, with the result in the log and an order for a sale (REQ-4 AC4 to
AC6, REQ-2 AC3, REQ-8 AC1 and AC3, REQ-10 AC1 and AC3)."""

import asyncio
import json
import logging
import os
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from httpx import AsyncClient
from procrastinate.testing import InMemoryConnector
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

import app.tasks
from app import worker
from app.auctions import bidding, closing
from app.auctions.clock import in_ms
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, AuctionBidder, BidSeal, Listing, Order, User
from app.log import seals
from app.payments import opening_orders
from app.settings import get_settings
from tests.auctions.test_bidding import (
    ENDED,
    People,
    add_lot,
    assert_refused,
    auction_row,
    bids,
    look_again,
    lot,
    people,
    saved_log,
)
from tests.auctions.test_extension import ends_in
from tests.listings.test_drafts import add_photo
from tests.log.test_chain import assert_unbroken
from tests.support.accounts import sign_in
from tests.support.rows import every_row
from tests.support.servers import run

__all__ = ["lot", "people"]

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]


@pytest.fixture
async def sessions() -> AsyncIterator[Sessions]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


async def end_now(
    db: AsyncSession, auction_id: int, ago: timedelta = timedelta(0)
) -> None:
    """Moves the auction's end to `ago` before now, as if the worker had not looked since."""
    await ends_in(db, auction_id, -ago)


async def orders(db: AsyncSession) -> list[Order]:
    await look_again(db)
    return list(
        await db.scalars(
            select(Order).order_by(Order.id).execution_options(populate_existing=True)
        )
    )


async def sale(people: People, lot: int) -> dict[str, int]:
    """Priya bids $12,000 and Dana $13,000 on Theo's $10,000 lot, so Dana leads at $12,100."""
    priya, dana = await people("Priya Raman"), await people("Dana Whitfield")
    await priya.accepted(lot, 12_000_00)
    await dana.accepted(lot, 13_000_00)
    theo = await people("Theo Lind")
    return {"priya": priya.user_id, "dana": dana.user_id, "theo": theo.user_id}


# A sale and its log


async def test_the_highest_maximum_wins_at_the_price_and_the_log_reveals_every_maximum(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sale(people, lot)
    await end_now(db, lot, timedelta(seconds=1))
    await closing.close_due(sessions)

    auction = await auction_row(db, lot)
    assert (auction.status, auction.current_price_cents, auction.bid_count) == (
        "sold",
        12_100_00,
        2,
    )
    assert auction.closed_at is not None
    assert auction.closed_at >= auction.ends_at

    log = await saved_log(db, lot)
    assert_unbroken(log)
    assert [entry.kind for entry in log] == [
        "opened",
        "bid",
        "bid",
        "revealed",
        "closed",
    ]
    revealed, closed = log[-2], log[-1]
    placed = await bids(db, lot)
    shown = revealed.data["bids"]
    assert [(each["bid"], each["maximum"]) for each in shown] == [
        (1, 12_000_00),
        (2, 13_000_00),
    ]
    for each, bid, entry in zip(shown, placed, log[1:3], strict=True):
        # Anyone can now check the maximum against the seal published with the bid.
        assert entry.data["seal"] == seals.seal(each["maximum"], each["salt"])
        sealed = await db.get(BidSeal, bid.id)
        assert sealed
        assert sealed.revealed_at == auction.closed_at
        key = get_settings().seal_key
        assert seals.decrypt_salt(sealed.encrypted_salt, key) == each["salt"]
    assert set(shown[0]) == {"bid", "maximum", "salt"}
    assert closed.data == {
        "time": in_ms(auction.closed_at),
        "winner": 2,
        "price": 12_100_00,
    }


async def test_a_sale_gets_one_order_with_the_fee_and_a_48_hour_deadline(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    who = await sale(people, lot)
    await end_now(db, lot)
    await closing.close_due(sessions)

    auction = await auction_row(db, lot)
    (order,) = await orders(db)
    assert (order.auction_id, order.buyer_id, order.seller_id) == (
        lot,
        who["dana"],
        who["theo"],
    )
    # 5% of $12,100 is $605.
    assert (order.final_price_cents, order.fee_cents, order.seller_amount_cents) == (
        12_100_00,
        605_00,
        11_495_00,
    )
    assert order.status == "awaiting_payment"
    assert auction.closed_at
    assert order.pay_by_at == auction.closed_at + timedelta(hours=48)
    assert (order.stripe_session_id, order.paid_at) == (None, None)


async def test_equal_maximums_go_to_the_earlier_bid_at_that_amount(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    priya, dana = await people("Priya Raman"), await people("Dana Whitfield")
    await priya.accepted(lot, 12_000_00)
    await dana.accepted(lot, 12_000_00)
    await end_now(db, lot)
    await closing.close_due(sessions)

    auction = await auction_row(db, lot)
    assert (auction.status, auction.current_price_cents) == ("sold", 12_000_00)
    assert (await saved_log(db, lot))[-1].data["winner"] == 1
    (order,) = await orders(db)
    assert (order.buyer_id, order.final_price_cents) == (priya.user_id, 12_000_00)


async def test_one_bidder_wins_at_the_starting_price(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    priya = await people("Priya Raman")
    await priya.accepted(lot, 15_000_00)
    await end_now(db, lot)
    await closing.close_due(sessions)
    (order,) = await orders(db)
    assert (order.buyer_id, order.final_price_cents, order.fee_cents) == (
        priya.user_id,
        10_000_00,
        500_00,
    )


async def test_a_lot_with_no_bids_is_unsold_with_no_order_and_nothing_to_reveal(
    db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await end_now(db, lot)
    await closing.close_due(sessions)

    auction = await auction_row(db, lot)
    assert (auction.status, auction.current_price_cents) == ("unsold", 10_000_00)
    assert auction.closed_at
    assert await orders(db) == []
    log = await saved_log(db, lot)
    assert_unbroken(log)
    assert [entry.kind for entry in log] == ["opened", "closed"]
    assert log[-1].data == {
        "time": in_ms(auction.closed_at),
        "winner": None,
        "price": None,
    }


async def test_open_pages_are_told_of_the_close(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sale(people, lot)
    await end_now(db, lot)
    async with await psycopg.AsyncConnection.connect(
        os.environ["DATABASE_URL"], autocommit=True
    ) as listener:
        await listener.execute("LISTEN auction_events")
        await closing.close_due(sessions)
        notices = [notice.payload async for notice in listener.notifies(timeout=1)]
    assert [json.loads(notice) for notice in notices] == [{"auction_id": lot}]


# On time and once


async def test_the_worker_closes_it_within_a_second_of_its_end(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sale(people, lot)
    end = await ends_in(db, lot, timedelta(seconds=2))
    loop = asyncio.create_task(worker.keep_time(sessions))
    try:
        for _ in range(200):
            await asyncio.sleep(0.05)
            if (await auction_row(db, lot)).status == "sold":
                break
    finally:
        loop.cancel()
    auction = await auction_row(db, lot)
    assert auction.status == "sold"
    assert auction.closed_at
    assert end <= auction.closed_at < end + timedelta(seconds=1)
    assert len(await orders(db)) == 1


async def test_a_worker_that_was_down_closes_it_once_on_its_first_pass(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sale(people, lot)
    await end_now(db, lot, timedelta(hours=3))
    await closing.close_due(sessions)

    auction = await auction_row(db, lot)
    assert auction.status == "sold"
    (order,) = await orders(db)
    # The 48 hours start when it closed, not when it was due.
    assert auction.closed_at
    assert order.pay_by_at == auction.closed_at + timedelta(hours=48)
    before = await every_row(db)
    await closing.close_due(sessions)
    assert await every_row(db) == before


async def test_two_workers_at_once_close_it_once(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sale(people, lot)
    await end_now(db, lot)
    await asyncio.gather(*(closing.close_due(sessions) for _ in range(5)))
    log = await saved_log(db, lot)
    assert [entry.kind for entry in log].count("closed") == 1
    assert [entry.kind for entry in log].count("revealed") == 1
    assert log[-1].kind == "closed"
    assert len(await orders(db)) == 1


async def test_a_worker_passes_over_an_auction_another_one_holds(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sale(people, lot)
    await end_now(db, lot)
    async with sessions() as holder:
        await holder.execute(select(Auction).with_for_update())
        async with asyncio.timeout(5):
            await closing.close_due(sessions)
        assert (await auction_row(db, lot)).status == "live"
    await closing.close_due(sessions)
    assert (await auction_row(db, lot)).status == "sold"


async def test_a_bid_that_extends_the_end_as_the_worker_looks_keeps_it_open(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    who = await sale(people, lot)
    end = await ends_in(db, lot, timedelta(seconds=1))
    async with sessions() as bidder:
        # The bid holds the auction's row and has moved its end, but has not committed yet.
        await bidding.place(bidder, lot, who["priya"], 14_000_00, uuid4())
        now = await db.scalar(select(func.clock_timestamp()))
        assert now
        # Until just after the end it had before the bid.
        await asyncio.sleep((end - now).total_seconds() + 0.1)
        async with asyncio.timeout(5):
            await closing.close_due(sessions)
        await bidder.commit()
    await closing.close_due(sessions)
    auction = await auction_row(db, lot)
    assert auction.status == "live"
    assert auction.ends_at > end + timedelta(minutes=1)
    assert await orders(db) == []
    assert "closed" not in [entry.kind for entry in await saved_log(db, lot)]


async def test_a_bid_after_the_end_but_before_the_close_is_refused_and_left_out(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sale(people, lot)
    await end_now(db, lot)
    late = await (await people("Priya Raman")).bid(lot, 20_000_00)
    assert_refused(late, 409, "auction_ended", ENDED)
    await closing.close_due(sessions)

    auction = await auction_row(db, lot)
    assert (auction.bid_count, auction.current_price_cents) == (2, 12_100_00)
    (order,) = await orders(db)
    assert order.final_price_cents == 12_100_00
    shown = (await saved_log(db, lot))[-2].data["bids"]
    assert [each["maximum"] for each in shown] == [12_000_00, 13_000_00]


async def test_a_cancelled_auction_past_its_end_is_never_closed_or_revealed(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sale(people, lot)
    await end_now(db, lot)
    await db.execute(
        update(Auction).where(Auction.id == lot).values(status="cancelled")
    )
    await db.commit()
    before = await every_row(db)
    await closing.close_due(sessions)
    await closing.close(db, lot)
    await db.commit()
    assert await every_row(db) == before
    assert all(
        sealed.revealed_at is None for sealed in await db.scalars(select(BidSeal))
    )


async def test_an_auction_before_its_end_is_left_alone(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sale(people, lot)
    before = await every_row(db)
    await closing.close_due(sessions)
    await closing.close(db, lot)
    await db.commit()
    assert await every_row(db) == before


# Failures


async def test_an_error_halfway_saves_nothing_and_the_next_pass_closes_it(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await sale(people, lot)
    await end_now(db, lot)
    before = await every_row(db)
    real, failures = opening_orders.open_order, 0

    async def fails_twice(*arguments: Any, **options: Any) -> Order:
        nonlocal failures
        if failures < 2:
            failures += 1
            raise RuntimeError("failed on purpose")
        return await real(*arguments, **options)

    monkeypatch.setattr(opening_orders, "open_order", fails_twice)
    with pytest.raises(ExceptionGroup):
        await closing.close_due(sessions)
    # The log entries, the reveal and the status are all undone with the order.
    assert await every_row(db) == before

    # Only what the worker's loop reports from here counts. The bids before it may each have logged
    # that their outbid email was not queued, which is not the close's doing.
    caplog.clear()
    loop = asyncio.create_task(worker.keep_time(sessions))
    try:
        for _ in range(100):
            await asyncio.sleep(0.05)
            if (await auction_row(db, lot)).status == "sold":
                break
    finally:
        loop.cancel()
    assert (await auction_row(db, lot)).status == "sold"
    assert len(await orders(db)) == 1
    # Only a line at the error level goes to Sentry.
    errors = [line for line in caplog.records if line.levelno >= logging.ERROR]
    assert len(errors) == 1


async def test_one_failed_close_does_not_stop_the_others(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await sale(people, lot)
    other = await add_lot(db, (await people("Theo Lind")).user_id)
    await end_now(db, lot)
    await end_now(db, other)

    async def fails(*_arguments: Any, **_options: Any) -> Order:
        raise RuntimeError("failed on purpose")

    monkeypatch.setattr(opening_orders, "open_order", fails)
    with pytest.raises(ExceptionGroup):
        await closing.close_due(sessions)
    assert (await auction_row(db, lot)).status == "live"
    assert (await auction_row(db, other)).status == "unsold"


# The lot as people see it


async def publish(db: AsyncSession, auction_id: int) -> int:
    """Gives the test's listing what a published one has, and returns its lot number."""
    listing_id = await db.scalar(
        select(Auction.listing_id).where(Auction.id == auction_id)
    )
    assert listing_id
    number = 2000 + auction_id
    await db.execute(
        update(Listing)
        .where(Listing.id == listing_id)
        .values(
            lot_number=number,
            title="Technics SL-1200 MK2",
            description="Serviced in 2025 with a new stylus.",
            category="Audio",
            location="Minneapolis, MN",
            status="published",
            published_at=func.now(),
        )
    )
    await add_photo(db, listing_id)
    return number


async def read_lot(
    client: AsyncClient, db: AsyncSession, number: int, user_id: int | None
) -> dict[str, Any]:
    client.cookies.clear()
    headers = {}
    if user_id is not None:
        user = await db.get(User, user_id)
        assert user
        headers = await sign_in(db, user)
    answer = await client.get(f"/api/lots/{number}", headers=headers)
    assert answer.status_code == 200, answer.text
    found: dict[str, Any] = answer.json()
    return found


async def test_a_sold_lot_shows_the_price_the_winner_and_the_close(
    people: People,
    client: AsyncClient,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
) -> None:
    who = await sale(people, lot)
    number = await publish(db, lot)
    await end_now(db, lot)
    await closing.close_due(sessions)
    auction = await auction_row(db, lot)
    (order,) = await orders(db)

    seen = await read_lot(client, db, number, None)
    assert (seen["status"], seen["price_cents"], seen["bid_count"]) == (
        "sold",
        12_100_00,
        2,
    )
    assert seen["winner_bidder_number"] == 2
    assert auction.closed_at
    assert seen["closed_at"] is not None
    assert seen["viewer"] is None

    won = (await read_lot(client, db, number, who["dana"]))["viewer"]
    assert (won["standing"], won["bidder_number"], won["order_id"]) == (
        "won",
        2,
        order.id,
    )
    lost = (await read_lot(client, db, number, who["priya"]))["viewer"]
    assert (lost["standing"], lost["bidder_number"], lost["order_id"]) == (
        "lost",
        1,
        None,
    )
    seller = (await read_lot(client, db, number, who["theo"]))["viewer"]
    assert (seller["is_seller"], seller["standing"], seller["order_id"]) == (
        True,
        None,
        None,
    )


async def test_an_unsold_lot_shows_no_winner(
    people: People,
    client: AsyncClient,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
) -> None:
    number = await publish(db, lot)
    await end_now(db, lot)
    await closing.close_due(sessions)
    seen = await read_lot(client, db, number, (await people("Priya Raman")).user_id)
    assert (seen["status"], seen["price_cents"], seen["winner_bidder_number"]) == (
        "unsold",
        10_000_00,
        None,
    )
    assert seen["closed_at"] is not None
    assert (seen["viewer"]["standing"], seen["viewer"]["order_id"]) == (None, None)


# The sample data


async def test_the_sample_data_has_the_technics_sale_and_the_unsold_lamp(
    db: AsyncSession,
) -> None:
    done = run("bin/sample-data", env=dict(os.environ))
    assert done.returncode == 0, done.stderr
    found = {
        listing.lot_number: (listing, auction)
        for listing, auction in await db.execute(
            select(Listing, Auction)
            .join(Auction, Auction.listing_id == Listing.id)
            .where(Auction.status.in_(("sold", "unsold")))
        )
    }
    assert sorted(found) == [1249, 1254]

    technics, sold = found[1254]
    assert technics.title == "Technics SL-1200 MK2"
    assert (sold.status, sold.bid_count, sold.current_price_cents) == (
        "sold",
        9,
        780_00,
    )
    log = await saved_log(db, sold.id)
    assert_unbroken(log)
    assert [entry.kind for entry in log][-2:] == ["revealed", "closed"]
    shown = log[-2].data["bids"]
    assert len(shown) == 9
    by_bid = {entry.data["bid"]: entry for entry in log if entry.kind == "bid"}
    for each in shown:
        assert by_bid[each["bid"]].data["seal"] == seals.seal(
            each["maximum"], each["salt"]
        )
    maximums = sorted((each["maximum"] for each in shown), reverse=True)
    assert maximums[:2] == [790_00, 770_00]
    assert log[-1].data["winner"] == 4
    assert log[-1].data["price"] == 780_00
    (order,) = await orders(db)
    assert (order.final_price_cents, order.fee_cents, order.seller_amount_cents) == (
        780_00,
        39_00,
        741_00,
    )
    winner = await db.scalar(
        select(AuctionBidder.user_id).where(
            AuctionBidder.auction_id == sold.id, AuctionBidder.bidder_number == 4
        )
    )
    assert order.buyer_id == winner

    lamp, unsold = found[1249]
    assert lamp.title == "Paper table lamp, 1970s"
    assert (unsold.status, unsold.bid_count, unsold.current_price_cents) == (
        "unsold",
        0,
        45_00,
    )
    assert [entry.kind for entry in await saved_log(db, unsold.id)] == [
        "opened",
        "closed",
    ]

    before = await every_row(db)
    assert run("bin/sample-data", env=dict(os.environ)).returncode == 0
    assert await every_row(db) == before


# The public copy (STR-37)


def publishing(queue: InMemoryConnector) -> list[tuple[int, str]]:
    """Each queued publication's auction and status."""
    return sorted(
        (job["args"]["auction_id"], job["status"])
        for job in queue.jobs.values()
        if job["task_name"] == "publish_log"
    )


async def test_the_close_queues_its_publishing_at_once(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sale(people, lot)
    unsold = await add_lot(db, (await people("Theo Lind")).user_id)
    await end_now(db, lot)
    await end_now(db, unsold)
    queue = InMemoryConnector()
    with app.tasks.app.replace_connector(queue):
        await closing.close_due(sessions)
    # Queued by the close itself, with no sweep run.
    assert publishing(queue) == sorted([(lot, "todo"), (unsold, "todo")])
    assert (await auction_row(db, lot)).status == "sold"


async def test_a_close_that_rolls_back_queues_nothing(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await sale(people, lot)
    await end_now(db, lot)

    async def fails(*_arguments: Any, **_options: Any) -> Order:
        raise RuntimeError("failed on purpose")

    monkeypatch.setattr(opening_orders, "open_order", fails)
    queue = InMemoryConnector()
    with app.tasks.app.replace_connector(queue):
        with pytest.raises(ExceptionGroup):
            await closing.close_due(sessions)
    assert publishing(queue) == []
    assert (await auction_row(db, lot)).status == "live"


async def test_an_auction_before_its_end_queues_nothing(
    db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    queue = InMemoryConnector()
    with app.tasks.app.replace_connector(queue):
        await closing.close_due(sessions)
    assert publishing(queue) == []
