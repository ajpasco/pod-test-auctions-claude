"""Create your account gives every message at once (BUG-34: REQ-1 AC2)."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.accounts.test_sign_up import add_invite, join
from tests.support.accounts import add_user
from tests.support.rows import every_row

pytestmark = pytest.mark.anyio

BAD_NAME = "Use 2 to 30 letters, numbers or spaces."
NAME_TAKEN = "That name is taken. Try another."
EMAIL_TAKEN = "That email already has an account. Sign in instead."
BAD_EMAIL = "Enter an email like name@example.com."
BAD_PASSWORD = "Use 12 to 128 characters."
NO_MATCH = "The passwords don't match."


@pytest.fixture
async def taken(db: AsyncSession) -> None:
    """Priya Raman, priya.raman@example.com, has an account."""
    await add_user(db, "Priya Raman")


async def test_a_taken_name_and_a_malformed_email_are_told_together(
    client: AsyncClient, db: AsyncSession, taken: None
) -> None:
    await add_invite(db)
    before = await every_row(db)
    response = await join(client, display_name="priya raman", email="priya@")
    assert response.json()["fields"] == {
        "display_name": NAME_TAKEN,
        "email": BAD_EMAIL,
    }
    assert (response.status_code, response.json()["code"]) == (409, "name_taken")
    assert response.json()["message"] == NAME_TAKEN
    assert await every_row(db) == before


async def test_a_taken_email_and_a_short_password_are_told_together(
    client: AsyncClient, db: AsyncSession, taken: None
) -> None:
    await add_invite(db)
    before = await every_row(db)
    response = await join(
        client,
        email="Priya.Raman@example.com",
        password="short",
        password_again="short",
    )
    assert response.json()["fields"] == {
        "email": EMAIL_TAKEN,
        "password": BAD_PASSWORD,
    }
    assert (response.status_code, response.json()["code"]) == (409, "email_taken")
    assert await every_row(db) == before


async def test_a_taken_name_and_email_beside_wrong_passwords(
    client: AsyncClient, db: AsyncSession, taken: None
) -> None:
    await add_invite(db)
    response = await join(
        client,
        display_name="Priya Raman",
        email="priya.raman@example.com",
        password="short",
        password_again="other",
    )
    assert response.json()["fields"] == {
        "display_name": NAME_TAKEN,
        "email": EMAIL_TAKEN,
        "password": BAD_PASSWORD,
        "password_again": NO_MATCH,
    }


async def test_without_a_working_invite_nothing_says_a_name_is_taken(
    client: AsyncClient, db: AsyncSession, taken: None
) -> None:
    response = await join(client, "made-up", display_name="Priya Raman", email="priya@")
    assert response.status_code == 422
    assert response.json()["fields"] == {"email": BAD_EMAIL}


@pytest.mark.parametrize(
    ("body", "status", "fields"),
    [
        (
            {"display_name": None, "email": "priya@"},
            422,
            {"display_name": BAD_NAME, "email": BAD_EMAIL},
        ),
        (
            {"display_name": "Priya Raman", "email": 5},
            409,
            {"display_name": NAME_TAKEN, "email": BAD_EMAIL},
        ),
        (
            {"display_name": "Priya Raman", "email": "a\0b@example.com"},
            409,
            {"display_name": NAME_TAKEN, "email": BAD_EMAIL},
        ),
        (
            {
                "display_name": "a\0b",
                "email": "priya.raman@example.com",
                "password": "",
            },
            409,
            {
                "display_name": BAD_NAME,
                "email": EMAIL_TAKEN,
                "password": BAD_PASSWORD,
                "password_again": NO_MATCH,
            },
        ),
    ],
)
async def test_odd_values_beside_a_wrong_field_get_their_own_messages(
    body: dict[str, object],
    status: int,
    fields: dict[str, str],
    client: AsyncClient,
    db: AsyncSession,
    taken: None,
) -> None:
    await add_invite(db)
    response = await join(client, **body)
    assert (response.status_code, response.json()["fields"]) == (status, fields)
