"""Once a Paid order's seller has deleted their account, the order offers no rating, and the API
refuses one and saves nothing, so no rating is kept against the shared "Deleted user" (REQ-9 AC1,
AC2, REQ-15 AC3; BUG-254; docs/mockup.html#b-paid)."""

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Order, Rating, User
from tests.accounts.test_deletion import delete, device, person
from tests.accounts.test_profiles import sale
from tests.accounts.test_ratings import headers_for, post, ratings_of, refused
from tests.support.accounts import add_user

pytestmark = pytest.mark.anyio

SELLER_GONE = {
    "code": "seller_deleted",
    "message": "This seller deleted their account, so they can't be rated.",
}


@pytest.fixture
async def theo(db: AsyncSession) -> User:
    return await person(db, "Theo Lindqvist")


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_user(db, "Priya Raman")


async def deleted(client: AsyncClient, db: AsyncSession, user: User) -> None:
    response = await delete(client, await device(db, user))
    assert response.status_code == 204, response.text
    client.cookies.clear()


async def every_rating(db: AsyncSession) -> int:
    await db.rollback()
    return await db.scalar(select(func.count()).select_from(Rating)) or 0


async def test_a_paid_order_whose_seller_has_an_account_offers_the_rating(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    paid = await sale(db, theo, priya, "paid")
    order = await client.get(
        f"/api/orders/{paid.id}", headers=await headers_for(db, priya)
    )
    assert order.status_code == 200, order.text
    shown = order.json()
    assert (shown["seller_name"], shown["seller_deleted"]) == ("Theo Lindqvist", False)
    response = await post(client, await headers_for(db, priya), paid, {"stars": 5})
    assert response.status_code == 201, response.text


async def test_once_the_seller_is_deleted_the_order_says_so_and_offers_no_rating(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    paid = await sale(db, theo, priya, "paid")
    await deleted(client, db, theo)
    order = await client.get(
        f"/api/orders/{paid.id}", headers=await headers_for(db, priya)
    )
    assert order.status_code == 200, order.text
    shown = order.json()
    assert (shown["status"], shown["rating"]) == ("paid", None)
    assert (shown["seller_name"], shown["seller_deleted"]) == ("Deleted user", True)


async def test_a_rating_posted_from_a_page_opened_before_the_deletion_is_refused(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    paid = await sale(db, theo, priya, "paid")
    # Priya's page was opened, and its headers made, while Theo still had his account.
    as_priya = await headers_for(db, priya)
    before = await every_rating(db)
    await deleted(client, db, theo)

    response = await post(
        client, as_priya, paid, {"stars": 1, "comment": "Never again."}
    )
    assert refused(response, 409, "seller_deleted") == SELLER_GONE
    assert await ratings_of(db, paid) == 0
    assert await every_rating(db) == before
    shared = await db.scalar(select(Order.seller_id).where(Order.id == paid.id))
    rated_shared = await db.scalar(
        select(func.count()).select_from(Rating).where(Rating.rated_id == shared)
    )
    assert rated_shared == 0
