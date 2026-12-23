"""An order, as its buyer and its seller see it, and to nobody else (REQ-8 AC1, AC3, AC6, AC8,
REQ-7 AC5; docs/mockup.html#b-order, #s-order-wait, #s-order, #b-unpaid)."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Notification, Order, User
from app.notify.messages import KINDS
from app.settings import get_settings
from tests.auctions.test_my_bids import bid, close_now, publish
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

LOT = 3254


@pytest.fixture
async def theo(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_user(db, "Priya Raman")


@pytest.fixture
async def ines(db: AsyncSession) -> User:
    return await add_user(db, "Ines Okafor")


@pytest.fixture
async def sold(db: AsyncSession, theo: User, priya: User, ines: User) -> Auction:
    """Theo's lot, sold to Priya for $780: her $790 beats Ines's $770 by the $10 increment."""
    auction = await publish(db, theo, LOT)
    await bid(db, auction, ines, 770_00)
    await bid(db, auction, priya, 790_00)
    await close_now(db, auction)
    return auction


@pytest.fixture
async def order(db: AsyncSession, sold: Auction) -> Order:
    found = await db.scalar(select(Order).where(Order.auction_id == sold.id))
    assert found is not None
    return found


async def open_order(
    client: AsyncClient, db: AsyncSession, who: User, order_id: int
) -> dict[str, Any]:
    response = await client.get(
        f"/api/orders/{order_id}", headers=await sign_in(db, who)
    )
    assert response.status_code == 200, response.text
    found: dict[str, Any] = response.json()
    return found


def every_value(found: object) -> list[object]:
    """Each value in an answer, however deep."""
    if isinstance(found, dict):
        return [inner for value in found.values() for inner in every_value(value)]
    if isinstance(found, list):
        return [inner for value in found for inner in every_value(value)]
    return [found]


async def test_the_buyer_sees_price_deadline_status_and_seller_with_no_fee_or_amount_owed(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order, sold: Auction
) -> None:
    found = await open_order(client, db, priya, order.id)
    closed_at = await db.scalar(select(Auction.closed_at).where(Auction.id == sold.id))
    assert closed_at is not None
    base = get_settings().r2_public_base_url
    assert found["id"] == order.id
    assert found["role"] == "buyer"
    assert found["lot_number"] == LOT
    assert found["title"] == f"Lot {LOT}"
    assert found["photo"]["small_url"] == f"{base}/photos/{LOT}/400.webp"
    assert found["seller_name"] == "Theo Lindqvist"
    assert found["status"] == "awaiting_payment"
    assert found["final_price_cents"] == 780_00
    assert found["paid_at"] is None
    assert found["rating"] is None
    # 48 hours from the close (REQ-8 AC1).
    pay_by = datetime.fromisoformat(found["pay_by_at"])
    assert pay_by == closed_at + timedelta(hours=48)
    # Only the seller sees the fee and the amount owed, so the answer has neither (REQ-8 AC8).
    assert "fee_cents" not in found
    assert "seller_amount_cents" not in found
    assert "buyer_name" not in found
    assert 39_00 not in every_value(found)
    assert 741_00 not in every_value(found)


async def test_the_seller_sees_the_5_percent_fee_and_the_amount_owed(
    client: AsyncClient, db: AsyncSession, theo: User, order: Order
) -> None:
    found = await open_order(client, db, theo, order.id)
    assert found["role"] == "seller"
    assert found["buyer_name"] == "Priya Raman"
    assert found["final_price_cents"] == 780_00
    assert found["fee_cents"] == 39_00
    assert found["seller_amount_cents"] == 741_00
    assert found["status"] == "awaiting_payment"
    assert "seller_name" not in found


async def test_the_lot_my_bids_my_listings_and_both_emails_all_lead_to_the_same_order(
    client: AsyncClient,
    db: AsyncSession,
    theo: User,
    priya: User,
    order: Order,
    sold: Auction,
) -> None:
    as_priya, as_theo = await sign_in(db, priya), await sign_in(db, theo)

    lot = (await client.get(f"/api/lots/{LOT}", headers=as_priya)).json()
    assert lot["viewer"]["order_id"] == order.id

    (won,) = (await client.get("/api/my-bids", headers=as_priya)).json()["bids"]
    assert won["standing"] == "won"
    assert won["order_id"] == order.id

    (listed,) = (await client.get("/api/my-listings", headers=as_theo)).json()[
        "listings"
    ]
    assert listed["order_id"] == order.id

    for kind, user in (("won", priya), ("sold", theo)):
        notification = await db.scalar(
            select(Notification).where(
                Notification.kind == kind,
                Notification.subject_id == sold.id,
                Notification.user_id == user.id,
            )
        )
        assert notification is not None, kind
        email = await KINDS[kind].write(db, notification)
        assert email.path == f"/orders/{order.id}", kind


async def test_a_third_account_and_an_admin_are_told_it_is_not_found_and_a_visitor_to_sign_in(
    client: AsyncClient, db: AsyncSession, order: Order
) -> None:
    sam = await add_user(db, "Sam Ortiz")
    dana = await add_user(db, "Dana Whitfield")
    await db.execute(update(User).where(User.id == dana.id).values(is_admin=True))
    await db.commit()

    missing = await client.get(
        f"/api/orders/{order.id + 1000}", headers=await sign_in(db, sam)
    )
    assert missing.status_code == 404, missing.text
    for who in (sam, dana):
        response = await client.get(
            f"/api/orders/{order.id}", headers=await sign_in(db, who)
        )
        assert response.status_code == 404, (who.display_name, response.text)
        # The same answer as for no order at all, so it never says one exists.
        assert response.json() == missing.json()
        assert response.json()["code"] == "order_not_found"

    visitor = await client.get(f"/api/orders/{order.id}")
    assert visitor.status_code == 401, visitor.text


@pytest.mark.parametrize("status", ["awaiting_payment", "paid", "unpaid"])
async def test_each_status_reaches_buyer_and_seller(
    client: AsyncClient,
    db: AsyncSession,
    theo: User,
    priya: User,
    order: Order,
    status: str,
) -> None:
    paid_at = func.now() if status == "paid" else None
    await db.execute(
        update(Order).where(Order.id == order.id).values(status=status, paid_at=paid_at)
    )
    await db.commit()
    for who in (priya, theo):
        found = await open_order(client, db, who, order.id)
        assert found["status"] == status
        assert (found["paid_at"] is not None) == (status == "paid")


async def test_a_suspended_buyer_can_still_open_their_order(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order
) -> None:
    await db.execute(
        update(User).where(User.id == priya.id).values(suspended_at=func.now())
    )
    await db.commit()
    found = await open_order(client, db, priya, order.id)
    assert found["role"] == "buyer"
    assert found["final_price_cents"] == 780_00


async def test_an_id_that_cannot_be_an_order_is_refused(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    response = await client.get("/api/orders/nothing", headers=await sign_in(db, priya))
    assert response.status_code == 422
