import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import csrf
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio


async def test_each_session_gets_its_own_account_and_token(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await add_user(db, "Priya Raman")
    dana = await add_user(db, "Dana Whitfield")
    dana.is_admin, dana.email_confirmed_at = True, None
    await db.commit()

    tokens = set()
    for user in (priya, dana, priya):
        headers = await sign_in(db, user)
        response = await client.get("/api/session", headers=headers)
        assert response.status_code == 200
        token = csrf.token_for(headers["Cookie"].partition("=")[2])
        assert response.json() == {
            "account_id": user.id,
            "display_name": user.display_name,
            "is_admin": user is dana,
            "email_confirmed": user is priya,
            "is_suspended": False,
            "csrf_token": token,
        }
        tokens.add(token)
    assert len(tokens) == 3


async def test_a_visitor_has_no_session(client: AsyncClient) -> None:
    response = await client.get("/api/session")
    assert response.status_code == 401
    assert response.json()["code"] == "not_signed_in"
