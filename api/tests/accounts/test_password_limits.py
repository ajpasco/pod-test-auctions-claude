"""A password of the wrong length gives both limits, at sign-up and on a reset (BUG-386: REQ-1's
table, AC2 and AC4; D-20)."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from tests.accounts.test_password_reset import add_link, complete
from tests.accounts.test_sign_in import add_person
from tests.accounts.test_sign_up import add_invite, join

pytestmark = pytest.mark.anyio

BOTH_LIMITS = "Use 12 to 128 characters."


@pytest.mark.parametrize("password", ["", "a" * 11, "a" * 129])
async def test_a_sign_up_password_of_the_wrong_length_gives_both_limits(
    password: str, client: AsyncClient, db: AsyncSession
) -> None:
    await add_invite(db)
    response = await join(client, password=password, password_again=password)
    assert response.status_code == 422
    assert response.json()["fields"]["password"] == BOTH_LIMITS


@pytest.mark.parametrize("password", ["a" * 12, "a" * 128])
async def test_a_sign_up_password_of_12_or_128_characters_is_accepted(
    password: str, client: AsyncClient, db: AsyncSession
) -> None:
    await add_invite(db)
    response = await join(client, password=password, password_again=password)
    assert response.status_code == 204


@pytest.mark.parametrize("password", ["a" * 11, "a" * 129])
async def test_a_new_password_of_the_wrong_length_gives_both_limits(
    password: str, client: AsyncClient, db: AsyncSession
) -> None:
    await add_link(db, await add_person(db))
    response = await complete(client, password=password)
    assert response.status_code == 422
    assert response.json()["fields"] == {"password": BOTH_LIMITS}


@pytest.mark.parametrize("password", ["b" * 12, "b" * 128])
async def test_a_new_password_of_12_or_128_characters_is_accepted(
    password: str, client: AsyncClient, db: AsyncSession
) -> None:
    person: User = await add_person(db)
    await add_link(db, person)
    assert (await complete(client, password=password)).status_code == 204
