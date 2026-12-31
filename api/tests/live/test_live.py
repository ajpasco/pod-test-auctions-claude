"""Live updates over /ws (REQ-5 AC1 and AC3, REQ-16 AC5).

The browser connects with the app's Origin and sends `{"lots": [lot numbers]}`. The API answers
with each lot's whole current state, then again whenever the lot changes, at most once every
200 ms for each lot. A refused request closes the connection with code 1008.
"""

import asyncio
import json
import time
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from datetime import datetime
from itertools import pairwise
from typing import Any
from uuid import uuid4

import pytest
import uvicorn
from fastapi import FastAPI
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed, InvalidStatus

from app.auctions import bidding, scheduling
from app.auctions.increments import increment
from app.db.models import Auction, Listing, User
from app.settings import get_settings
from tests.support.accounts import add_user
from tests.support.servers import port, running, status, wait_until

pytestmark = pytest.mark.anyio

FIELDS = {
    "lot_number",
    "status",
    "price_cents",
    "bid_count",
    "ends_at",
    "increment_cents",
    "starts_at",
}
REFUSED = 1008


@pytest.fixture
async def copy() -> AsyncIterator[FastAPI]:
    """One copy of the API, run in this process so that a test can look inside it."""
    from app.main import app

    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port(4), log_level="warning")
    )
    serving = asyncio.create_task(server.serve())
    while not server.started:
        assert not serving.done(), "the API did not start"
        await asyncio.sleep(0.05)
    yield app
    server.should_exit = True
    await serving


@pytest.fixture
def second_copy() -> Iterator[int]:
    """Another copy of the API, in a process of its own. Returns its port."""
    with running("uvicorn", "app.main:app", "--port", str(port(5))):
        wait_until(lambda: status(f"http://127.0.0.1:{port(5)}/healthz") == 200)
        yield port(5)


class Viewer:
    """One open page's live connection."""

    def __init__(self, socket: ClientConnection) -> None:
        self.socket = socket

    async def follow(self, *lots: object) -> None:
        await self.socket.send(json.dumps({"lots": list(lots)}))

    async def next(self, seconds: float = 1.0) -> dict[str, Any]:
        message: dict[str, Any] = json.loads(
            await asyncio.wait_for(self.socket.recv(), seconds)
        )
        return message

    async def all_for(self, seconds: float) -> list[tuple[float, dict[str, Any]]]:
        """Every message in the next `seconds`, with the time each arrived."""
        got: list[tuple[float, dict[str, Any]]] = []
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            try:
                got.append((time.monotonic(), await self.next(left)))
            except TimeoutError:
                break
        return got

    async def nothing_for(self, seconds: float) -> None:
        assert await self.all_for(seconds) == []

    async def refused(self) -> None:
        """The API closed the connection as refused."""
        with pytest.raises(ConnectionClosed):
            await asyncio.wait_for(self.socket.recv(), 5)
        assert self.socket.close_code == REFUSED


def app_origin() -> str:
    return get_settings().app_origin


@asynccontextmanager
async def watching(
    on: int, *lots: int, origin: str | None = "app"
) -> AsyncIterator[Viewer]:
    """A page on the copy at port `on` that follows `lots` and has had their first states."""
    async with connect(
        f"ws://127.0.0.1:{on}/ws",
        origin=app_origin() if origin == "app" else origin,  # type: ignore[arg-type]
        open_timeout=5,
    ) as socket:
        viewer = Viewer(socket)
        if lots:
            await viewer.follow(*lots)
            first = [await viewer.next() for _ in set(lots)]
            assert {message["lot_number"] for message in first} == set(lots)
        yield viewer


async def publish(db: AsyncSession, seller: User, number: int) -> int:
    """A published, live lot with a starting price of $10,000. Returns its auction's ID."""
    listing = Listing(
        seller_id=seller.id,
        lot_number=number,
        title=f"Lot {number}",
        description="A test lot.",
        category="Cameras",
        location="Minneapolis, MN",
        starting_price_cents=10_000_00,
        length_days=3,
        status="published",
        published_at=func.now(),
    )
    db.add(listing)
    await db.flush()
    auction = await scheduling.schedule(db, listing)
    await db.commit()
    return auction.id


async def bid(
    db: AsyncSession, auction_id: int, user: User, maximum_cents: int
) -> None:
    await bidding.place(db, auction_id, user.id, maximum_cents, uuid4())
    await db.commit()


async def state_of(db: AsyncSession, auction_id: int) -> dict[str, Any]:
    """What the database says, in a message's shape."""
    await db.rollback()
    row = (
        await db.execute(
            select(Listing.lot_number, Auction)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Auction.id == auction_id)
            .execution_options(populate_existing=True)
        )
    ).one()
    number, auction = row
    return {
        "lot_number": number,
        "status": auction.status,
        "price_cents": auction.current_price_cents,
        "bid_count": auction.bid_count,
        "ends_at": auction.ends_at,
        "increment_cents": increment(auction.current_price_cents),
        "starts_at": auction.starts_at,
    }


def same(message: dict[str, Any], expected: dict[str, Any]) -> None:
    assert set(message) == FIELDS
    got = {
        **message,
        "ends_at": datetime.fromisoformat(message["ends_at"]),
        "starts_at": datetime.fromisoformat(message["starts_at"]),
    }
    assert got == expected


@pytest.fixture
async def people(db: AsyncSession) -> dict[str, User]:
    return {
        name: await add_user(db, name)
        for name in (
            "Theo Lind",
            "Priya Raman",
            "Sam Ortiz",
            "Ana Wu",
            "Kai Berg",
            "Lea Moss",
        )
    }


async def test_a_bid_reaches_a_viewer_within_a_second(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    async with watching(port(4), 2001) as viewer:
        bid_at = time.monotonic()
        await bid(db, auction, people["Priya Raman"], 12_000_00)
        message = await viewer.next()
        assert time.monotonic() - bid_at < 1
        same(message, await state_of(db, auction))
        assert (message["price_cents"], message["bid_count"]) == (10_000_00, 1)


async def test_the_first_message_is_the_current_state(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    await bid(db, auction, people["Priya Raman"], 12_000_00)
    await bid(db, auction, people["Sam Ortiz"], 15_000_00)
    async with watching(port(4)) as viewer:
        await viewer.follow(2001)
        same(await viewer.next(), await state_of(db, auction))


async def test_a_page_hears_only_the_lots_it_follows(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    followed = await publish(db, people["Theo Lind"], 2001)
    other = await publish(db, people["Theo Lind"], 2002)
    async with watching(port(4), 2001) as viewer:
        await bid(db, other, people["Priya Raman"], 12_000_00)
        await viewer.nothing_for(0.6)
        await bid(db, followed, people["Priya Raman"], 12_000_00)
        assert (await viewer.next())["lot_number"] == 2001


async def test_a_new_list_replaces_the_old_one(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    first = await publish(db, people["Theo Lind"], 2001)
    second = await publish(db, people["Theo Lind"], 2002)
    async with watching(port(4), 2001) as viewer:
        await viewer.follow(2002)
        assert (await viewer.next())["lot_number"] == 2002
        await bid(db, first, people["Priya Raman"], 12_000_00)
        await viewer.nothing_for(0.6)
        await bid(db, second, people["Priya Raman"], 12_000_00)
        assert (await viewer.next())["lot_number"] == 2002


async def test_everyone_watching_sees_the_same_price_and_end(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    async with watching(port(4), 2001) as one, watching(port(4), 2001) as two:
        await bid(db, auction, people["Priya Raman"], 12_000_00)
        first, second = await one.next(), await two.next()
        assert first == second
        same(first, await state_of(db, auction))


async def test_two_api_copies_send_their_viewers_the_same_state(
    copy: FastAPI, second_copy: int, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    async with (
        watching(port(4), 2001) as here,
        watching(second_copy, 2001) as there,
    ):
        bid_at = time.monotonic()
        await bid(db, auction, people["Priya Raman"], 12_000_00)
        first, second = await here.next(), await there.next()
        assert time.monotonic() - bid_at < 1
        assert first == second
        same(first, await state_of(db, auction))


async def test_a_bid_that_rolls_back_sends_nothing(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    async with watching(port(4), 2001) as viewer:
        await bidding.place(db, auction, people["Priya Raman"].id, 12_000_00, uuid4())
        await db.rollback()
        # The rollback expired the test's own rows; read Priya's again.
        await db.refresh(people["Priya Raman"])
        await viewer.nothing_for(1)
        # It was listening all along.
        await bid(db, auction, people["Priya Raman"], 12_000_00)
        assert (await viewer.next())["bid_count"] == 1


async def test_50_bids_in_a_second_send_a_few_messages_ending_with_the_last_price(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    bidders = [user for name, user in people.items() if name != "Theo Lind"]
    async with watching(port(4), 2001) as viewer:
        listening = asyncio.create_task(viewer.all_for(2.5))
        started = time.monotonic()
        for number in range(50):
            await asyncio.sleep(max(0, started + number * 0.02 - time.monotonic()))
            # Each beats the last by far more than the increment, so every one is accepted.
            await bid(db, auction, bidders[number % 5], 20_000_00 + number * 5_000_00)
        took = time.monotonic() - started
        got = await listening
    assert took < 1.5, f"the 50 bids took {took:.2f} seconds"
    assert 1 <= len(got) <= 6, [message for _, message in got]
    times = [arrived for arrived, _ in got]
    assert all(later - earlier > 0.15 for earlier, later in pairwise(times))
    final = await state_of(db, auction)
    assert final["bid_count"] == 50
    same(got[-1][1], final)


async def test_a_connection_from_another_origin_is_refused(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    await publish(db, people["Theo Lind"], 2001)
    for origin in ("http://evil.example", f"https://{get_settings().app_host}x", None):
        with pytest.raises(InvalidStatus) as refused:
            async with watching(port(4), origin=origin):
                pass
        assert refused.value.response.status_code == 403, origin


async def test_wrong_requests_are_refused_and_other_viewers_carry_on(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    seller = people["Theo Lind"]
    auction = await publish(db, seller, 2001)
    draft = Listing(seller_id=seller.id, title="A draft")
    # Even one that somehow has a number already.
    numbered = Listing(seller_id=seller.id, title="A draft", lot_number=3001)
    db.add_all([draft, numbered])
    await db.commit()
    wrong: list[str | bytes] = [
        json.dumps({"lots": [2001] * 101}),
        json.dumps({"lots": [draft.id]}),
        json.dumps({"lots": [3001]}),
        json.dumps({"lots": [9999]}),
        json.dumps({"lots": [2001, -1]}),
        json.dumps({"lots": [2**63]}),
        json.dumps({"lots": ["2001"]}),
        json.dumps({"lots": "2001"}),
        json.dumps({"lots": [2001], "more": 1}),
        json.dumps([2001]),
        json.dumps({}),
        "not json",
        "{" * 10_000,
        b"\x00\x01",
    ]
    async with watching(port(4), 2001) as bystander:
        for junk in wrong:
            async with watching(port(4)) as viewer:
                await viewer.socket.send(junk)
                await viewer.refused()
        await bid(db, auction, people["Priya Raman"], 12_000_00)
        assert (await bystander.next())["bid_count"] == 1


async def test_a_hundred_lots_are_allowed(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    await publish(db, people["Theo Lind"], 2001)
    async with watching(port(4)) as viewer:
        await viewer.follow(*[2001] * 100)
        assert (await viewer.next())["lot_number"] == 2001


async def test_no_message_names_a_leader_a_maximum_or_an_account(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    priya, sam = people["Priya Raman"], people["Sam Ortiz"]
    async with watching(port(4), 2001) as viewer:
        await bid(db, auction, priya, 50_000_00)
        await bid(db, auction, sam, 20_000_00)
        got = [message for _, message in await viewer.all_for(1.5)]
    assert got
    secret = {
        "50000",
        "5000000",
        "20000",
        "2000000",
        *(user.display_name for user in people.values()),
        *(user.email for user in people.values()),
    }
    for message in got:
        assert set(message) == FIELDS
        values = {str(value) for value in message.values()}
        assert not values & secret, message
    same(got[-1], await state_of(db, auction))


async def test_leaving_the_page_leaves_nothing_behind(
    copy: FastAPI, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    hub = copy.state.live
    async with watching(port(4), 2001):
        assert not hub.holds_nothing()
    wait_until_async = time.monotonic() + 5
    while not hub.holds_nothing():
        assert time.monotonic() < wait_until_async, "the API kept the viewer"
        await asyncio.sleep(0.05)
    # A change to a lot no one watches leaves nothing either.
    await bid(db, auction, people["Priya Raman"], 12_000_00)
    await asyncio.sleep(0.5)
    assert hub.holds_nothing()
