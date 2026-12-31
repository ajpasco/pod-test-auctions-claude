"""The lot and My bids carry the won order's status beside its ID, so Pay shows only while the
order awaits payment, and View order once it is Paid or Unpaid (REQ-8 AC1, AC4, REQ-21 AC2;
BUG-171; docs/mockup.html#b-won, #b-mybids)."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Order, User
from tests.auctions.test_my_bids import bid, close_now, publish
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio


@pytest.fixture
async def theo(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_user(db, "Priya Raman")


@pytest.fixture
async def sam(db: AsyncSession) -> User:
    return await add_user(db, "Sam Ortiz")


async def won_by(
    db: AsyncSession, seller: User, winner: User, loser: User, number: int
) -> tuple[Auction, Order]:
    """A lot the winner won over the loser, closed, with its order awaiting payment."""
    auction = await publish(db, seller, number)
    await bid(db, auction, loser, 120_00)
    await bid(db, auction, winner, 150_00)
    await close_now(db, auction)
    order = await db.scalar(select(Order).where(Order.auction_id == auction.id))
    assert order is not None
    return auction, order


async def set_status(db: AsyncSession, order: Order, status: str) -> None:
    await db.execute(update(Order).where(Order.id == order.id).values(status=status))
    await db.commit()


async def viewer(
    client: AsyncClient, db: AsyncSession, user: User, number: int
) -> dict[str, Any]:
    response = await client.get(f"/api/lots/{number}", headers=await sign_in(db, user))
    assert response.status_code == 200, response.text
    seen: dict[str, Any] = response.json()["viewer"]
    return seen


async def my_bid(
    client: AsyncClient, db: AsyncSession, user: User, number: int
) -> dict[str, Any]:
    response = await client.get("/api/my-bids", headers=await sign_in(db, user))
    assert response.status_code == 200, response.text
    (row,) = [each for each in response.json()["bids"] if each["lot_number"] == number]
    found: dict[str, Any] = row
    return found


@pytest.mark.parametrize("status", ["awaiting_payment", "paid", "unpaid"])
async def test_the_winner_reads_the_orders_status_on_the_lot_and_my_bids(
    client: AsyncClient,
    db: AsyncSession,
    theo: User,
    priya: User,
    sam: User,
    status: str,
) -> None:
    _, order = await won_by(db, theo, priya, sam, 3101)
    await set_status(db, order, status)

    lot = await viewer(client, db, priya, 3101)
    assert (lot["order_id"], lot["order_status"]) == (order.id, status)
    row = await my_bid(client, db, priya, 3101)
    assert (row["order_id"], row["order_status"]) == (order.id, status)


async def test_no_one_but_the_winner_is_given_the_order_or_its_status(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, sam: User
) -> None:
    await won_by(db, theo, priya, sam, 3102)
    for user in (sam, theo):
        lot = await viewer(client, db, user, 3102)
        assert (lot["order_id"], lot["order_status"]) == (None, None)
    row = await my_bid(client, db, sam, 3102)
    assert (row["order_id"], row["order_status"]) == (None, None)


async def test_live_and_unsold_lots_have_no_order_status(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    live = await publish(db, theo, 3103)
    await bid(db, live, priya, 120_00)
    assert (await viewer(client, db, priya, 3103))["order_status"] is None
    assert (await my_bid(client, db, priya, 3103))["order_status"] is None


async def test_each_won_lot_on_my_bids_carries_its_own_orders_status(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, sam: User
) -> None:
    statuses = {3111: "awaiting_payment", 3112: "paid", 3113: "unpaid"}
    orders = {}
    for number, status in statuses.items():
        _, order = await won_by(db, theo, priya, sam, number)
        await set_status(db, order, status)
        orders[number] = order.id
    response = await client.get("/api/my-bids", headers=await sign_in(db, priya))
    assert response.status_code == 200, response.text
    found = {
        each["lot_number"]: (each["order_id"], each["order_status"])
        for each in response.json()["bids"]
    }
    assert found == {
        number: (orders[number], status) for number, status in statuses.items()
    }
