"""A wrong password typed to delete an account counts as a wrong sign-in try for its email, and
the sign-in pause stops deletion too (BUG-243; REQ-1 AC6, REQ-15 AC2)."""

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import RateLimit
from tests.accounts.test_deletion import (
    ORIGIN,
    PASSWORD,
    delete,
    device,
    person,
    signed_in,
    sold,
    user_row,
)

pytestmark = pytest.mark.anyio

EMAIL = "priya.raman@example.com"
PAUSED = {
    "code": "sign_in_paused",
    "message": "Too many tries. Sign in again in 15 minutes, or reset your password.",
}


async def attempt_sign_in(
    client: AsyncClient, password: str, email: str = EMAIL
) -> Response:
    client.cookies.clear()
    return await client.post(
        "/api/auth/sign-in",
        json={"email": email, "password": password},
        headers=ORIGIN,
    )


async def test_five_wrong_deletion_passwords_pause_deletion_even_with_the_right_one(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await person(db, "Priya Raman")
    headers = await device(db, priya)
    for _ in range(5):
        assert (await delete(client, headers, "a guess")).status_code == 422
    response = await delete(client, headers)
    assert (response.status_code, response.json()) == (429, PAUSED)
    assert (await user_row(db, priya.id)).deleted_at is None
    assert await signed_in(client, headers)


async def test_wrong_deletion_passwords_pause_sign_in_for_that_email(
    client: AsyncClient, db: AsyncSession
) -> None:
    # The address is stored with capitals; sign-in's tries are counted in lower case.
    priya = await person(db, "Priya Raman", "Priya.Raman@Example.com")
    headers = await device(db, priya)
    for _ in range(5):
        assert (await delete(client, headers, "a guess")).status_code == 422
    response = await attempt_sign_in(client, PASSWORD)
    assert (response.status_code, response.json()) == (429, PAUSED)
    # Only that email is paused.
    await person(db, "Theo Lind")
    other = await attempt_sign_in(client, PASSWORD, "theo.lind@example.com")
    assert other.status_code == 204


async def test_wrong_sign_in_passwords_pause_deletion(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await person(db, "Priya Raman")
    headers = await device(db, priya)
    for _ in range(5):
        assert (await attempt_sign_in(client, "a guess")).status_code == 401
    response = await delete(client, headers)
    assert (response.status_code, response.json()) == (429, PAUSED)
    assert (await user_row(db, priya.id)).deleted_at is None


async def test_wrong_tries_of_both_kinds_add_up_to_the_pause(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await person(db, "Priya Raman")
    headers = await device(db, priya)
    for _ in range(3):
        assert (await delete(client, headers, "a guess")).status_code == 422
    for _ in range(2):
        assert (await attempt_sign_in(client, "a guess")).status_code == 401
    response = await delete(client, headers)
    assert (response.status_code, response.json()) == (429, PAUSED)


async def test_the_right_password_refused_as_unsettled_is_not_counted_as_a_wrong_one(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await person(db, "Priya Raman")
    theo = await person(db, "Theo Lind")
    await sold(db, theo, priya, 3040, paid=False)
    headers = await device(db, priya)
    for _ in range(4):
        assert (await delete(client, headers, "a guess")).status_code == 422
    for _ in range(3):
        assert (await delete(client, headers)).status_code == 409
    # Four wrong tries so far, so the fifth sign-in try is still let through.
    assert (await attempt_sign_in(client, PASSWORD)).status_code == 204


async def test_a_wrong_deletion_password_leaves_one_try_under_a_sign_in_key(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await person(db, "Priya Raman")
    headers = await device(db, priya)
    assert (await delete(client, headers, "a guess")).status_code == 422
    await db.rollback()
    keys = (await db.scalars(select(RateLimit.key))).all()
    assert len(keys) == 1 and keys[0].startswith("sign-in:")
    assert EMAIL not in keys[0]
