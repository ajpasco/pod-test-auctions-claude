"""Joining by invite (REQ-1 AC1 and AC2, REQ-11 AC3)."""

import asyncio
import hashlib
import os
from datetime import timedelta
from http.cookies import SimpleCookie

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AdminAction, Invite, Session, User
from tests.support.accounts import add_user
from tests.support.rows import every_row

pytestmark = pytest.mark.anyio

ORIGIN = {"Origin": f"http://{os.environ['APP_HOST']}"}
TOKEN = "the-token-of-an-emailed-link"
INVITED = "marcus.invited@example.com"
PASSWORD = "correct horse battery"
WEEK = timedelta(days=7)

BAD_NAME = "Use 2 to 30 letters, numbers or spaces."
BAD_EMAIL = "Enter an email like name@example.com."
BAD_PASSWORD = "Use at least 12 characters."
NO_MATCH = "The passwords don't match."
NAME_TAKEN = "That name is taken. Try another."
EMAIL_TAKEN = "That email already has an account. Sign in instead."
EXPIRED = (
    410,
    {
        "code": "invite_expired",
        "message": "This invite link has been used or has expired. Ask for a new one.",
    },
)

GOOD = {
    "display_name": "Marcus Oyelaran",
    "email": "marcus@example.com",
    "password": PASSWORD,
    "password_again": PASSWORD,
}


async def add_invite(
    db: AsyncSession, token: str = TOKEN, lasts: timedelta = WEEK
) -> Invite:
    """An invite whose email has gone out."""
    admin = await db.scalar(select(User).where(User.is_admin))
    if admin is None:
        admin = await add_user(db, "Dana Whitfield")
        admin.is_admin = True
    action = AdminAction(admin_id=admin.id, action="invite")
    db.add(action)
    await db.flush()
    made = Invite(
        email=INVITED,
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        admin_action_id=action.id,
        expires_at=func.now() + lasts,
    )
    db.add(made)
    await db.commit()
    return made


async def join(client: AsyncClient, token: str = TOKEN, **changed: object) -> Response:
    """Sends the form from a browser that holds no cookie."""
    client.cookies.clear()
    return await client.post(
        "/api/sign-up", json={"token": token, **GOOD, **changed}, headers=ORIGIN
    )


async def check(client: AsyncClient, token: str = TOKEN) -> Response:
    return await client.post(
        "/api/sign-up/check", json={"token": token}, headers=ORIGIN
    )


def answer(response: Response) -> tuple[int, object]:
    return response.status_code, response.json()


async def accounts(db: AsyncSession) -> int:
    """How many people have joined. The admin who invites them does not count."""
    await db.rollback()
    found = await db.scalar(
        select(func.count()).select_from(User).where(User.is_admin.is_(False))
    )
    return found or 0


async def test_a_good_form_makes_the_account_and_signs_the_person_in(
    client: AsyncClient, db: AsyncSession
) -> None:
    invite = await add_invite(db)
    assert (await check(client)).status_code == 204
    response = await join(client)
    assert response.status_code == 204

    user = (await db.scalars(select(User).where(User.is_admin.is_(False)))).one()
    assert (user.display_name, user.email) == ("Marcus Oyelaran", "marcus@example.com")
    assert (user.password_hash or "").startswith("$argon2id$")
    # Confirming the email comes later, and an invite gives no rights.
    assert user.email_confirmed_at is None
    assert not user.is_admin

    (header,) = response.headers.get_list("set-cookie")
    sent = SimpleCookie(header)["lotline_session"]
    assert sent["httponly"] and sent["secure"]
    assert sent["samesite"].lower() == "lax"
    assert sent["path"] == "/"
    assert int(sent["max-age"]) == 30 * 24 * 60 * 60
    client.cookies.clear()
    me = await client.get(
        "/api/me", headers={"Cookie": f"lotline_session={sent.value}"}
    )
    assert me.json() == {"display_name": "Marcus Oyelaran"}

    await db.refresh(invite)
    assert invite.used_at is not None
    assert invite.new_user_id == user.id
    assert invite.email is None
    rows = str(await every_row(db))
    for secret in (INVITED, TOKEN, PASSWORD, sent.value):
        assert secret not in rows


async def test_the_new_account_can_sign_in_again(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_invite(db)
    await join(client)
    client.cookies.clear()
    response = await client.post(
        "/api/auth/sign-in",
        json={"email": GOOD["email"], "password": PASSWORD},
        headers=ORIGIN,
    )
    assert response.status_code == 204


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("display_name", "", BAD_NAME),
        ("display_name", "Marcus!", BAD_NAME),
        ("email", "", BAD_EMAIL),
        ("email", "marcus@example", BAD_EMAIL),
        ("email", f"{'a' * 250}@example.com", BAD_EMAIL),
        ("password_again", "", NO_MATCH),
        ("password_again", "correct horse batterY", NO_MATCH),
    ],
)
async def test_a_wrong_field_is_refused_with_its_message(
    client: AsyncClient, db: AsyncSession, field: str, value: str, message: str
) -> None:
    await add_invite(db)
    before = await every_row(db)
    response = await join(client, **{field: value})
    assert response.status_code == 422
    assert response.json()["fields"] == {field: message}
    assert "set-cookie" not in response.headers
    assert await every_row(db) == before


@pytest.mark.parametrize("password", ["", "short"])
async def test_a_wrong_password_is_refused_with_its_message(
    client: AsyncClient, db: AsyncSession, password: str
) -> None:
    await add_invite(db)
    before = await every_row(db)
    response = await join(client, password=password, password_again="shor")
    assert response.status_code == 422
    assert response.json()["fields"] == {
        "password": BAD_PASSWORD,
        "password_again": NO_MATCH,
    }
    assert await every_row(db) == before


async def test_an_empty_form_names_every_field(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_invite(db)
    response = await join(client, **dict.fromkeys(GOOD, ""))
    assert response.status_code == 422
    assert response.json()["fields"] == {
        "display_name": BAD_NAME,
        "email": BAD_EMAIL,
        "password": BAD_PASSWORD,
        "password_again": NO_MATCH,
    }
    assert await accounts(db) == 0


@pytest.mark.parametrize(
    ("name", "allowed"),
    [
        ("M", False),
        ("Ma", True),
        ("M" * 30, True),
        ("M" * 31, False),
        ("Anne-Marie", False),
    ],
)
async def test_a_name_has_2_to_30_letters_numbers_or_spaces(
    client: AsyncClient, db: AsyncSession, name: str, allowed: bool
) -> None:
    await add_invite(db)
    response = await join(client, display_name=name)
    if allowed:
        assert response.status_code == 204
    else:
        assert response.json()["fields"] == {"display_name": BAD_NAME}
    assert await accounts(db) == int(allowed)


@pytest.mark.parametrize(
    ("length", "allowed"), [(11, False), (12, True), (128, True), (129, False)]
)
async def test_a_password_has_12_to_128_characters(
    client: AsyncClient, db: AsyncSession, length: int, allowed: bool
) -> None:
    await add_invite(db)
    password = "p" * length
    response = await join(client, password=password, password_again=password)
    if allowed:
        assert response.status_code == 204
    else:
        assert response.json()["fields"] == {"password": BAD_PASSWORD}
    assert await accounts(db) == int(allowed)


@pytest.mark.parametrize(
    ("changed", "code", "fields"),
    [
        ({"display_name": "pRIYA rAMAN"}, "name_taken", {"display_name": NAME_TAKEN}),
        (
            {"email": "PRIYA.Raman@Example.com"},
            "email_taken",
            {"email": EMAIL_TAKEN},
        ),
        (
            {"display_name": "PRIYA RAMAN", "email": "Priya.Raman@example.com"},
            "name_taken",
            {"display_name": NAME_TAKEN, "email": EMAIL_TAKEN},
        ),
    ],
)
async def test_a_taken_name_or_email_is_refused_in_any_letter_case(
    client: AsyncClient,
    db: AsyncSession,
    changed: dict[str, str],
    code: str,
    fields: dict[str, str],
) -> None:
    await add_user(db, "Priya Raman")
    await add_invite(db)
    before = await every_row(db)
    response = await join(client, **changed)
    assert answer(response) == (
        409,
        {"code": code, "message": next(iter(fields.values())), "fields": fields},
    )
    assert "set-cookie" not in response.headers
    assert await every_row(db) == before
    # The invite is not used up.
    assert (await join(client)).status_code == 204


async def test_a_used_link_is_refused(client: AsyncClient, db: AsyncSession) -> None:
    await add_invite(db)
    assert (await join(client)).status_code == 204
    before = await every_row(db)
    client.cookies.clear()
    assert answer(await check(client)) == EXPIRED
    other = await join(client, display_name="Omar Haddad", email="omar@example.com")
    assert answer(other) == EXPIRED
    assert "set-cookie" not in other.headers
    assert await every_row(db) == before


async def test_a_link_lasts_until_its_expiry(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_invite(db, "late", timedelta(0))
    await add_invite(db, "in time", timedelta(minutes=1))
    assert answer(await check(client, "late")) == EXPIRED
    assert answer(await join(client, "late")) == EXPIRED
    assert await accounts(db) == 0
    assert (await check(client, "in time")).status_code == 204
    assert (await join(client, "in time")).status_code == 204


@pytest.mark.parametrize("token", ["", "made-up", "a\0b", "é"])
async def test_a_made_up_token_is_refused(
    client: AsyncClient, db: AsyncSession, token: str
) -> None:
    await add_invite(db)
    # One whose email has not gone out yet has no token to match.
    (await add_invite(db, "unsent")).token_hash = None
    await db.commit()
    # It learns nothing about who has an account.
    taken = {"display_name": "Dana Whitfield", "email": "dana.whitfield@example.com"}
    before = await every_row(db)
    assert answer(await check(client, token)) == EXPIRED
    assert answer(await join(client, token)) == EXPIRED
    assert answer(await join(client, token, **taken)) == EXPIRED
    assert await every_row(db) == before


async def test_two_people_with_one_link_make_one_account(
    client: AsyncClient, db: AsyncSession
) -> None:
    for number in range(5):
        token = f"link {number}"
        await add_invite(db, token)
        answers = await asyncio.gather(
            *(
                join(
                    client,
                    token,
                    display_name=f"Guest {number} {who}",
                    email=f"guest{number}{who}@example.com",
                )
                for who in "ab"
            )
        )
        first, second = sorted(answers, key=lambda response: response.status_code)
        assert first.status_code == 204
        assert answer(second) == EXPIRED
        assert "set-cookie" not in second.headers
        assert await accounts(db) == number + 1
    assert len((await db.scalars(select(Session))).all()) == 5


async def test_one_name_taken_twice_at_the_same_moment_makes_one_account(
    client: AsyncClient, db: AsyncSession
) -> None:
    for number in range(5):
        tokens = [f"link {number} {who}" for who in "ab"]
        for token in tokens:
            await add_invite(db, token)
        answers = await asyncio.gather(
            *(
                join(
                    client,
                    token,
                    display_name=f"Guest {number}",
                    email=f"{token.replace(' ', '')}@example.com",
                )
                for token in tokens
            )
        )
        first, second = sorted(answers, key=lambda response: response.status_code)
        assert first.status_code == 204
        assert second.status_code == 409
        assert second.json()["fields"] == {"display_name": NAME_TAKEN}
        assert await accounts(db) == number + 1


async def test_joining_from_another_site_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_invite(db)
    before = await every_row(db)
    for path in ("/api/sign-up", "/api/sign-up/check"):
        for headers in ({}, {"Origin": "https://evil.example"}):
            response = await client.post(
                path, json={"token": TOKEN, **GOOD}, headers=headers
            )
            assert response.json()["code"] == "wrong_origin"
    assert await every_row(db) == before
