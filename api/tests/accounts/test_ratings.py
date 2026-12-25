"""The buyer rates the seller of a paid order, once (REQ-9 AC1, AC3, REQ-11 AC6;
docs/mockup.html#b-paid, #b-rate-error, #b-rated). The seller rates no one (founder, 2026-12-21)."""

import asyncio
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import csrf
from app.db.models import Order, Rating, User
from app.settings import get_settings
from tests.accounts.test_profiles import profile, sale
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

ORIGIN = get_settings().app_origin


@pytest.fixture
async def theo(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_user(db, "Priya Raman")


@pytest.fixture
async def paid(db: AsyncSession, theo: User, priya: User) -> Order:
    """Theo's Technics, sold to Priya and paid."""
    return await sale(db, theo, priya, "paid")


async def headers_for(db: AsyncSession, user: User) -> dict[str, str]:
    """The headers a signed-in browser sends with a change."""
    session = await sign_in(db, user)
    token = csrf.token_for(session["Cookie"].partition("=")[2])
    return {**session, "Origin": ORIGIN, "X-CSRF-Token": token}


async def post(
    client: AsyncClient, headers: dict[str, str], order: Order, body: dict[str, Any]
) -> Response:
    return await client.post(
        f"/api/orders/{order.id}/rating", headers=headers, json=body
    )


async def ratings_of(db: AsyncSession, order: Order) -> int:
    count = await db.scalar(
        select(func.count()).select_from(Rating).where(Rating.order_id == order.id)
    )
    return count or 0


def refused(response: Response, status: int, code: str) -> dict[str, Any]:
    assert response.status_code == status, response.text
    answer: dict[str, Any] = response.json()
    assert answer["code"] == code
    return answer


async def test_the_buyer_posts_5_stars_and_a_comment_and_the_order_and_profile_show_it(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, paid: Order
) -> None:
    before = await profile(client, theo)
    assert before["rating_count"] == 0
    assert before["average_stars"] is None

    as_priya = await headers_for(db, priya)
    comment = "Well packed, and it runs at perfect speed."
    response = await post(client, as_priya, paid, {"stars": 5, "comment": comment})
    assert response.status_code == 201, response.text
    assert response.json() == {"stars": 5, "comment": comment}

    order = await client.get(f"/api/orders/{paid.id}", headers=as_priya)
    assert order.json()["rating"] == {"stars": 5, "comment": comment}

    after = await profile(client, theo)
    assert after["rating_count"] == 1
    assert after["average_stars"] == 5
    assert [shown["comment"] for shown in after["comments"]] == [comment]
    assert after["comments"][0]["stars"] == 5

    rating = await db.scalar(select(Rating).where(Rating.order_id == paid.id))
    assert rating is not None
    assert (rating.rater_id, rating.rated_id) == (priya.id, theo.id)


async def test_a_second_rating_moves_the_average(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, paid: Order
) -> None:
    ines = await add_user(db, "Ines Okafor")
    other = await sale(db, theo, ines, "paid")
    response = await post(client, await headers_for(db, priya), paid, {"stars": 5})
    assert response.status_code == 201, response.text
    response = await post(client, await headers_for(db, ines), other, {"stars": 2})
    assert response.status_code == 201, response.text
    shown = await profile(client, theo)
    assert shown["rating_count"] == 2
    assert shown["average_stars"] == 3.5


async def test_a_rating_with_no_comment_counts_but_adds_no_comment(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, paid: Order
) -> None:
    response = await post(
        client, await headers_for(db, priya), paid, {"stars": 4, "comment": ""}
    )
    assert response.status_code == 201, response.text
    assert response.json() == {"stars": 4, "comment": None}
    shown = await profile(client, theo)
    assert shown["rating_count"] == 1
    assert shown["comments"] == []


async def test_the_seller_cannot_rate_the_buyer(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, paid: Order
) -> None:
    response = await post(
        client, await headers_for(db, theo), paid, {"stars": 1, "comment": "Hm."}
    )
    answer = refused(response, 403, "only_the_buyer_rates")
    assert answer["message"] == "Only the buyer can rate this order."
    assert await ratings_of(db, paid) == 0
    assert (await profile(client, priya))["rating_count"] == 0


@pytest.mark.parametrize("stars", [None, 0, 6, -1])
async def test_no_stars_is_refused_with_the_message_beside_the_stars(
    stars: int | None,
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    paid: Order,
) -> None:
    response = await post(
        client,
        await headers_for(db, priya),
        paid,
        {"stars": stars, "comment": "Well packed."},
    )
    answer = refused(response, 422, "invalid_fields")
    assert answer["message"] == "Choose 1 to 5 stars."
    assert answer["fields"] == {"stars": "Choose 1 to 5 stars."}
    assert await ratings_of(db, paid) == 0


async def test_a_comment_of_500_characters_is_taken(
    client: AsyncClient, db: AsyncSession, priya: User, paid: Order
) -> None:
    comment = "é" * 500
    response = await post(
        client, await headers_for(db, priya), paid, {"stars": 3, "comment": comment}
    )
    assert response.status_code == 201, response.text
    assert response.json()["comment"] == comment


async def test_a_comment_of_501_characters_is_refused(
    client: AsyncClient, db: AsyncSession, priya: User, paid: Order
) -> None:
    response = await post(
        client, await headers_for(db, priya), paid, {"stars": 3, "comment": "é" * 501}
    )
    answer = refused(response, 422, "invalid_fields")
    assert answer["fields"] == {"comment": "Keep the comment to 500 characters."}
    assert await ratings_of(db, paid) == 0


async def test_rating_twice_keeps_the_first(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, paid: Order
) -> None:
    as_priya = await headers_for(db, priya)
    first = await post(client, as_priya, paid, {"stars": 5, "comment": "Great."})
    assert first.status_code == 201, first.text
    second = await post(client, as_priya, paid, {"stars": 1, "comment": "Changed."})
    answer = refused(second, 409, "already_rated")
    assert answer["message"] == "You've rated this order. Ratings can't be changed."
    shown = await profile(client, theo)
    assert shown["rating_count"] == 1
    assert shown["average_stars"] == 5


async def test_a_double_click_makes_one_rating(
    client: AsyncClient, db: AsyncSession, priya: User, paid: Order
) -> None:
    as_priya = await headers_for(db, priya)
    answers = await asyncio.gather(
        *(post(client, as_priya, paid, {"stars": 5}) for _ in range(3))
    )
    assert sorted(answer.status_code for answer in answers) == [201, 409, 409]
    assert await ratings_of(db, paid) == 1


@pytest.mark.parametrize("status", ["awaiting_payment", "unpaid"])
async def test_an_order_not_paid_cannot_be_rated(
    status: str,
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    paid: Order,
) -> None:
    await db.execute(
        update(Order).where(Order.id == paid.id).values(status=status, paid_at=None)
    )
    await db.commit()
    response = await post(client, await headers_for(db, priya), paid, {"stars": 5})
    answer = refused(response, 409, "order_not_paid")
    assert answer["message"] == "You can rate the seller once the order is paid."
    assert await ratings_of(db, paid) == 0


async def test_a_third_account_is_told_there_is_no_such_order(
    client: AsyncClient, db: AsyncSession, paid: Order
) -> None:
    ines = await add_user(db, "Ines Okafor")
    response = await post(client, await headers_for(db, ines), paid, {"stars": 1})
    refused(response, 404, "order_not_found")
    assert await ratings_of(db, paid) == 0


async def test_an_admin_who_is_neither_side_is_told_there_is_no_such_order(
    client: AsyncClient, db: AsyncSession, paid: Order
) -> None:
    admin = await add_user(db, "Ada Admin")
    admin.is_admin = True
    await db.commit()
    response = await post(client, await headers_for(db, admin), paid, {"stars": 1})
    refused(response, 404, "order_not_found")
    assert await ratings_of(db, paid) == 0


async def test_a_suspended_buyer_is_refused(
    client: AsyncClient, db: AsyncSession, priya: User, paid: Order
) -> None:
    as_priya = await headers_for(db, priya)
    await db.execute(
        update(User).where(User.id == priya.id).values(suspended_at=func.now())
    )
    await db.commit()
    response = await post(client, as_priya, paid, {"stars": 5})
    answer = refused(response, 403, "account_suspended")
    assert answer["message"] == "Your account is suspended."
    assert await ratings_of(db, paid) == 0


async def test_a_visitor_is_asked_to_sign_in(client: AsyncClient, paid: Order) -> None:
    response = await post(client, {"Origin": ORIGIN}, paid, {"stars": 5})
    refused(response, 401, "not_signed_in")


async def test_a_comment_with_html_is_kept_as_its_text(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, paid: Order
) -> None:
    comment = '<script>alert("hi")</script><b>Great</b> & quick'
    response = await post(
        client, await headers_for(db, priya), paid, {"stars": 5, "comment": comment}
    )
    assert response.status_code == 201, response.text
    assert response.json()["comment"] == comment
    shown = await profile(client, theo)
    assert shown["comments"][0]["comment"] == comment
