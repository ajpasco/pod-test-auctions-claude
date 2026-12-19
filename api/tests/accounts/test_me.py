from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

REFUSED = {"code": "not_signed_in", "message": "Sign in to continue."}


async def test_each_account_gets_only_its_own_name(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await sign_in(db, await add_user(db, "Priya Raman"))
    theo = await sign_in(db, await add_user(db, "Theo Lind"))

    for headers, name in ((priya, "Priya Raman"), (theo, "Theo Lind")):
        response = await client.get("/api/me", headers=headers)
        assert response.status_code == 200
        assert response.json() == {"display_name": name}


async def test_no_session_is_refused(client: AsyncClient) -> None:
    response = await client.get("/api/me")
    assert response.status_code == 401
    assert response.json() == REFUSED


async def test_unknown_session_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_user(db, "Priya Raman")
    response = await client.get(
        "/api/me", headers={"Cookie": "lotline_session=made-up"}
    )
    assert response.status_code == 401
    assert response.json() == REFUSED


async def test_expired_session_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    user = await add_user(db, "Priya Raman")
    expired = await sign_in(db, user, lasts=timedelta(seconds=-1))
    response = await client.get("/api/me", headers=expired)
    assert response.status_code == 401
    assert response.json() == REFUSED


async def test_deleted_account_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    user = await add_user(db, "Priya Raman")
    headers = await sign_in(db, user)
    user.deleted_at = func.now()
    await db.commit()
    response = await client.get("/api/me", headers=headers)
    assert response.status_code == 401
    assert response.json() == REFUSED
