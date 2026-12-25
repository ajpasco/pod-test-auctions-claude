"""An admin sees who wrote each rating on a profile, and removes an abusive one with a reason
(STR-50: REQ-9 AC2, AC3, REQ-11 AC1, AC3, REQ-15 AC1, AC3, D-24; docs/mockup.html#a-rating,
#a-rating-remove). Also BUG-248: a profile counts only the ratings received as a seller."""

from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AdminAction, Order, Rating, User
from tests.accounts.test_profiles import START, profile, rate, sale
from tests.admin.test_invites import add_admin, browser
from tests.support.accounts import add_user, sign_in
from tests.support.rows import every_row

pytestmark = pytest.mark.anyio

REASON = "Personal insult."
NO_REASON = "Give a reason of up to 500 characters."


@pytest.fixture
async def dana(db: AsyncSession) -> User:
    return await add_admin(db)


@pytest.fixture
async def admin(db: AsyncSession, dana: User) -> dict[str, str]:
    return await browser(db, dana)


@pytest.fixture
async def theo(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


@pytest.fixture
async def owen(db: AsyncSession) -> User:
    return await add_user(db, "Owen Castellano")


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_user(db, "Priya Raman")


async def ratings_of(
    client: AsyncClient, headers: dict[str, str] | None, user: User, page: int = 1
) -> Response:
    return await client.get(
        f"/api/admin/accounts/{user.id}/ratings",
        params={"page": page},
        headers=headers,
    )


async def listed(
    client: AsyncClient, headers: dict[str, str], user: User
) -> list[dict[str, Any]]:
    response = await ratings_of(client, headers, user)
    assert response.status_code == 200, response.text
    rows: list[dict[str, Any]] = response.json()["ratings"]
    return rows


async def removal(
    client: AsyncClient,
    headers: dict[str, str],
    rating: Rating,
    reason: object = REASON,
) -> Response:
    return await client.post(
        f"/api/admin/ratings/{rating.id}/remove",
        json={"reason": reason},
        headers=headers,
    )


async def removals(db: AsyncSession) -> list[AdminAction]:
    await db.rollback()
    return list(
        await db.scalars(
            select(AdminAction).where(AdminAction.action == "remove_rating")
        )
    )


async def is_removed(db: AsyncSession, rating: Rating) -> bool:
    rating_id = rating.id
    await db.rollback()
    removed_by = await db.scalar(
        select(Rating.removed_by_id).where(Rating.id == rating_id)
    )
    return removed_by is not None


async def rows_keeping(
    db: AsyncSession, *kept: object
) -> dict[str, list[tuple[object, ...]]]:
    """Every row, read after a rollback, with these objects loaded again so their IDs still read."""
    rows = await every_row(db)
    for each in kept:
        await db.refresh(each)
    return rows


async def delete_account(db: AsyncSession, user: User) -> None:
    """What account deletion leaves: no name, no email, and the ratings they wrote lose them."""
    user.email = None
    user.display_name = None
    user.password_hash = None
    user.deleted_at = START
    for rating in await db.scalars(select(Rating).where(Rating.rater_id == user.id)):
        rating.rater_id = None
    await db.commit()


async def test_removing_the_2_star_of_2_and_5_leaves_5_from_1_rating_and_one_entry(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    dana: User,
    theo: User,
    owen: User,
    priya: User,
) -> None:
    abusive = await rate(
        db, owen, theo, 2, "Comment containing a personal insult.", START
    )
    await rate(db, priya, theo, 5, "Keeps perfect time.", START - timedelta(days=30))
    before = await profile(client, theo)
    assert (before["average_stars"], before["rating_count"]) == (3.5, 2)

    response = await removal(client, admin, abusive)

    assert response.status_code == 204, response.text
    after = await profile(client, theo)
    assert (after["average_stars"], after["rating_count"]) == (5.0, 1)
    assert [each["comment"] for each in after["comments"]] == ["Keeps perfect time."]
    assert [row["stars"] for row in await listed(client, admin, theo)] == [5]
    [line] = await removals(db)
    assert (line.admin_id, line.rating_id, line.reason) == (dana.id, abusive.id, REASON)
    assert line.user_id is None and line.listing_id is None


async def test_an_admin_sees_each_rating_with_its_writer_newest_first(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    theo: User,
    owen: User,
    priya: User,
) -> None:
    newer = await rate(
        db, owen, theo, 2, "Comment containing a personal insult.", START
    )
    older = await rate(
        db, priya, theo, 5, "Keeps perfect time.", START - timedelta(days=30)
    )

    response = await ratings_of(client, admin, theo)

    assert response.status_code == 200, response.text
    answer = response.json()
    assert (answer["page"], answer["pages"]) == (1, 1)
    assert [
        (row["id"], row["writer_name"], row["stars"], row["comment"])
        for row in answer["ratings"]
    ] == [
        (newer.id, "Owen Castellano", 2, "Comment containing a personal insult."),
        (older.id, "Priya Raman", 5, "Keeps perfect time."),
    ]
    assert answer["ratings"][0]["created_at"].startswith("2026-10-01T12:00:00")


async def test_a_visitor_the_rated_person_and_another_account_get_no_writer(
    client: AsyncClient, db: AsyncSession, theo: User, owen: User, priya: User
) -> None:
    await rate(db, owen, theo, 2, "Comment containing a personal insult.", START)
    other = await add_user(db, "Ines Moreau")

    for headers in (None, await sign_in(db, theo), await sign_in(db, other)):
        shown = await client.get(f"/api/profiles/{theo.id}", headers=headers)
        assert shown.status_code == 200, shown.text
        for told in ("Owen Castellano", "writer", "rater"):
            assert told not in shown.text
        listed = await ratings_of(client, headers, theo)
        assert listed.status_code in (401, 403), listed.text
        assert "Owen Castellano" not in listed.text


async def test_a_suspended_admin_gets_no_writer(
    client: AsyncClient, db: AsyncSession, dana: User, theo: User, owen: User
) -> None:
    await rate(db, owen, theo, 2, "Rude.", START)
    headers = await browser(db, dana)
    dana.suspended_at = START
    await db.commit()

    listed = await ratings_of(client, headers, theo)

    assert listed.status_code == 403, listed.text
    assert "Owen Castellano" not in listed.text


async def test_a_rating_whose_writer_deleted_their_account_names_no_one_even_to_an_admin(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    theo: User,
    owen: User,
) -> None:
    rating = await rate(
        db, owen, theo, 2, "Comment containing a personal insult.", START
    )
    await delete_account(db, owen)

    response = await ratings_of(client, admin, theo)

    assert response.status_code == 200, response.text
    [row] = response.json()["ratings"]
    assert row["id"] == rating.id
    assert row["writer_name"] is None
    assert "Owen" not in response.text
    assert "Deleted user" not in response.text
    removed = await removal(client, admin, rating)
    assert removed.status_code == 204, removed.text


async def test_removing_the_only_rating_leaves_no_ratings(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str], theo: User, owen: User
) -> None:
    rating = await rate(db, owen, theo, 1, "Abusive words.", START)

    response = await removal(client, admin, rating)

    assert response.status_code == 204, response.text
    after = await profile(client, theo)
    assert (after["average_stars"], after["rating_count"]) == (None, 0)
    assert after["comments"] == []
    listed = await ratings_of(client, admin, theo)
    assert listed.json() == {"page": 1, "pages": 1, "ratings": []}


@pytest.mark.parametrize("reason", ["", "   ", "x" * 501, None])
async def test_no_reason_or_one_too_long_is_refused_and_the_rating_stays(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    theo: User,
    owen: User,
    reason: object,
) -> None:
    rating = await rate(db, owen, theo, 2, "Rude.", START)
    before = await rows_keeping(db, rating, theo)

    response = await removal(client, admin, rating, reason)

    assert response.status_code == 422, response.text
    assert response.json()["fields"] == {"reason": NO_REASON}
    assert await rows_keeping(db, theo) == before
    assert (await profile(client, theo))["rating_count"] == 1


async def test_a_reason_of_500_characters_is_enough(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str], theo: User, owen: User
) -> None:
    rating = await rate(db, owen, theo, 2, "Rude.", START)

    response = await removal(client, admin, rating, "x" * 500)

    assert response.status_code == 204, response.text
    [line] = await removals(db)
    assert line.reason == "x" * 500


async def test_removing_twice_makes_one_entry(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    dana: User,
    theo: User,
    owen: User,
) -> None:
    rating = await rate(db, owen, theo, 2, "Rude.", START)
    other_admin = await browser(db, await add_admin(db, "Rae Okonkwo"))

    first = await removal(client, admin, rating)
    second = await removal(client, other_admin, rating, "Said twice.")

    assert first.status_code == 204, first.text
    assert second.status_code == 204, second.text
    [line] = await removals(db)
    assert (line.admin_id, line.reason) == (dana.id, REASON)
    assert (await profile(client, theo))["rating_count"] == 0


async def test_the_writer_cannot_rate_the_same_order_again_after_a_removal(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    theo: User,
    owen: User,
) -> None:
    rating = await rate(db, owen, theo, 2, "Rude.", START)
    assert (await removal(client, admin, rating)).status_code == 204
    as_owen = await browser(db, owen)

    again = await client.post(
        f"/api/orders/{rating.order_id}/rating",
        json={"stars": 5, "comment": "Fine now."},
        headers=as_owen,
    )

    assert again.status_code == 409, again.text
    assert again.json()["code"] == "already_rated"
    after = await profile(client, theo)
    assert (after["average_stars"], after["rating_count"]) == (None, 0)


async def test_an_ordinary_account_or_the_rated_person_cannot_remove_a_rating(
    client: AsyncClient, db: AsyncSession, theo: User, owen: User, priya: User
) -> None:
    rating = await rate(db, owen, theo, 2, "Rude.", START)
    before = await rows_keeping(db, rating, theo, owen, priya)

    for person in (priya, theo, owen):
        response = await removal(client, await browser(db, person), rating)
        assert response.status_code == 403, response.text
        assert response.json()["code"] == "not_admin"
    visitor = await client.post(
        f"/api/admin/ratings/{rating.id}/remove", json={"reason": REASON}
    )
    assert visitor.status_code in (401, 403), visitor.text

    for table, rows in (await rows_keeping(db, rating)).items():
        if table != "sessions":
            assert rows == before[table], table
    assert not await is_removed(db, rating)


async def test_a_rating_without_a_comment_can_still_be_found_and_removed(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str], theo: User, owen: User
) -> None:
    rating = await rate(db, owen, theo, 1, None, START)
    assert (await profile(client, theo))["comments"] == []

    [row] = await listed(client, admin, theo)
    assert (row["id"], row["stars"], row["comment"]) == (rating.id, 1, None)
    response = await removal(client, admin, rating)

    assert response.status_code == 204, response.text
    assert (await profile(client, theo))["rating_count"] == 0
    assert len(await removals(db)) == 1


async def test_an_unknown_rating_or_account_is_not_found(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str], owen: User
) -> None:
    missing = Rating(id=2**62, order_id=1, rated_id=1, stars=1)
    response = await removal(client, admin, missing)
    assert response.status_code == 404, response.text
    assert response.json()["code"] == "rating_not_found"

    await delete_account(db, owen)
    for user_id in (owen.id, 2**62):
        found = await client.get(
            f"/api/admin/accounts/{user_id}/ratings", headers=admin
        )
        assert found.status_code == 404, found.text
        assert found.json()["code"] == "account_not_found"


async def test_the_admin_list_pages_by_20_and_leaves_out_removed_ratings(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str], dana: User, theo: User
) -> None:
    for day in range(21):
        rater = await add_user(db, f"Buyer {day}")
        await rate(db, rater, theo, 4, f"Note {day}", START + timedelta(days=day))
    gone = await add_user(db, "Removed Rater")
    await rate(db, gone, theo, 1, "Gone.", START + timedelta(days=99), removed_by=dana)

    first = (await ratings_of(client, admin, theo)).json()
    second = (await ratings_of(client, admin, theo, 2)).json()

    assert (first["page"], first["pages"], len(first["ratings"])) == (1, 2, 20)
    assert first["ratings"][0]["comment"] == "Note 20"
    assert (second["page"], [row["comment"] for row in second["ratings"]]) == (
        2,
        ["Note 0"],
    )


async def test_a_profile_counts_only_the_ratings_received_as_a_seller(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    theo: User,
    owen: User,
) -> None:
    """BUG-248: the seller rating the buyer back is not a rating of the buyer as a seller."""
    await rate(db, owen, theo, 5, "Packed beautifully.", START)
    bought: Order = await sale(db, owen, theo)
    db.add(
        Rating(
            order_id=bought.id,
            rater_id=owen.id,
            rated_id=theo.id,
            stars=1,
            comment="Paid slowly.",
            created_at=START,
        )
    )
    await db.commit()

    shown = await profile(client, theo)

    assert (shown["average_stars"], shown["rating_count"]) == (5, 1)
    assert [each["comment"] for each in shown["comments"]] == ["Packed beautifully."]
    assert [row["comment"] for row in await listed(client, admin, theo)] == [
        "Packed beautifully."
    ]
