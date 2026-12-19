"""Signing in and out (REQ-1 AC5 to AC7)."""

import asyncio
import os
import statistics
import time
from datetime import timedelta
from http.cookies import Morsel, SimpleCookie

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import csrf, passwords
from app.db.models import RateLimit, Session, User
from tests.support.accounts import add_user
from tests.support.servers import run

pytestmark = pytest.mark.anyio

ORIGIN = {"Origin": f"http://{os.environ['APP_HOST']}"}
PASSWORD = "correct horse battery"
EMAIL = "priya.raman@example.com"
UNKNOWN = "nobody@example.com"
WRONG = "wrong"
MINUTE = timedelta(minutes=1)

NO_MATCH = (
    401,
    {
        "code": "wrong_credentials",
        "message": "That email and password don't match.",
    },
)
PAUSED = (
    429,
    {
        "code": "sign_in_paused",
        "message": "Too many tries. Sign in again in 15 minutes, or reset your password.",
    },
)


async def add_person(db: AsyncSession, name: str = "Priya Raman") -> User:
    user = await add_user(db, name)
    user.password_hash = passwords.hash_password(PASSWORD)
    await db.commit()
    return user


async def attempt(
    client: AsyncClient, email: str = EMAIL, password: str = WRONG
) -> Response:
    """One try from a browser that holds no cookie."""
    client.cookies.clear()
    return await client.post(
        "/api/auth/sign-in",
        json={"email": email, "password": password},
        headers=ORIGIN,
    )


def answer(response: Response) -> tuple[int, object]:
    return response.status_code, response.json()


def cookie(response: Response) -> Morsel[str]:
    (header,) = response.headers.get_list("set-cookie")
    return SimpleCookie(header)["lotline_session"]


def as_browser(token: str) -> dict[str, str]:
    return {"Cookie": f"lotline_session={token}"}


async def pass_time(db: AsyncSession, passed: timedelta) -> None:
    """Moves what the app has recorded into the past."""
    await db.execute(
        update(RateLimit).values(window_started_at=RateLimit.window_started_at - passed)
    )
    await db.execute(update(Session).values(expires_at=Session.expires_at - passed))
    await db.commit()


async def test_the_right_password_starts_a_session(
    client: AsyncClient, db: AsyncSession
) -> None:
    user = await add_person(db)
    response = await attempt(client, password=PASSWORD)
    assert response.status_code == 204

    sent = cookie(response)
    assert sent["httponly"] and sent["secure"]
    assert sent["samesite"].lower() == "lax"
    assert sent["path"] == "/"
    assert sent["domain"] == ""
    assert int(sent["max-age"]) == 30 * 24 * 60 * 60
    assert len(sent.value) >= 43  # 32 random bytes

    me = await client.get("/api/me", headers=as_browser(sent.value))
    assert me.json() == {"display_name": "Priya Raman"}
    stored = (await db.scalars(select(Session))).one()
    assert stored.user_id == user.id
    assert sent.value not in stored.token_hash


async def test_an_email_matches_in_any_letter_case(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_person(db)
    assert (await attempt(client, EMAIL.upper(), PASSWORD)).status_code == 204


async def test_a_wrong_password_and_an_unknown_email_read_the_same(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_person(db)
    no_password = await add_user(db, "Dana Whitfield")
    for email in (EMAIL, UNKNOWN, no_password.email or "", "", "not an email", "a\0b"):
        response = await attempt(client, email)
        assert answer(response) == NO_MATCH, email
        assert "set-cookie" not in response.headers
    assert (await db.scalars(select(Session))).all() == []


async def test_a_deleted_account_cannot_sign_in(
    client: AsyncClient, db: AsyncSession
) -> None:
    user = await add_person(db)
    user.deleted_at = func.now()
    await db.commit()
    assert answer(await attempt(client, password=PASSWORD)) == NO_MATCH


async def test_an_unknown_email_takes_as_long_as_a_wrong_password(
    client: AsyncClient, db: AsyncSession
) -> None:
    for name in ("Priya Raman", "Theo Lind"):
        await add_person(db, name)
    await attempt(client)  # The first request also opens a database connection.

    async def seconds(email: str) -> float:
        start = time.perf_counter()
        assert answer(await attempt(client, email)) == NO_MATCH
        return time.perf_counter() - start

    known, unknown = [], []
    for number in range(4):
        known.append(await seconds("theo.lind@example.com"))
        unknown.append(await seconds(f"nobody{number}@example.com"))
    assert 0.5 < statistics.median(unknown) / statistics.median(known) < 2


async def test_five_wrong_passwords_pause_sign_in(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_person(db)
    await add_person(db, "Theo Lind")
    for _ in range(5):
        assert answer(await attempt(client)) == NO_MATCH
    for email in (EMAIL, EMAIL.upper()):
        response = await attempt(client, email, PASSWORD)
        assert answer(response) == PAUSED
        assert "set-cookie" not in response.headers
    assert (await db.scalars(select(Session))).all() == []
    # Only that email is paused.
    other = await attempt(client, "theo.lind@example.com", PASSWORD)
    assert other.status_code == 204


async def test_an_unknown_email_pauses_the_same_way(client: AsyncClient) -> None:
    answers = [answer(await attempt(client, UNKNOWN)) for _ in range(7)]
    assert answers == [NO_MATCH] * 5 + [PAUSED] * 2


async def test_the_pause_lasts_15_minutes_from_when_it_began(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_person(db)
    for _ in range(5):
        await attempt(client)
    await pass_time(db, 14 * MINUTE)
    # Trying during the pause does not make it longer.
    assert answer(await attempt(client, password=PASSWORD)) == PAUSED
    await pass_time(db, MINUTE)
    assert (await attempt(client, password=PASSWORD)).status_code == 204
    # The tries before the pause no longer count.
    answers = [answer(await attempt(client)) for _ in range(6)]
    assert answers == [NO_MATCH] * 5 + [PAUSED]


async def test_any_five_wrong_passwords_within_15_minutes_count(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_person(db)
    assert answer(await attempt(client)) == NO_MATCH
    await pass_time(db, 14 * MINUTE)
    for _ in range(3):
        assert answer(await attempt(client)) == NO_MATCH
    await pass_time(db, 2 * MINUTE)
    # The first is now 16 minutes old, so these are the fourth and the fifth.
    for _ in range(2):
        assert answer(await attempt(client)) == NO_MATCH
    assert answer(await attempt(client, password=PASSWORD)) == PAUSED
    # The pause began with the fifth, though the second is soon 15 minutes old.
    await pass_time(db, 14 * MINUTE)
    assert answer(await attempt(client, password=PASSWORD)) == PAUSED


async def test_the_right_password_is_not_counted_as_a_wrong_one(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_person(db)
    for _ in range(6):
        assert (await attempt(client, password=PASSWORD)).status_code == 204
    for _ in range(4):
        assert answer(await attempt(client)) == NO_MATCH
    assert (await attempt(client, password=PASSWORD)).status_code == 204


async def test_tries_at_the_same_moment_do_not_get_round_the_pause(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_person(db)
    answers = await asyncio.gather(*(attempt(client) for _ in range(20)))
    assert (
        sorted(response.status_code for response in answers) == [401] * 5 + [429] * 15
    )


async def test_the_record_of_tries_holds_no_email(
    client: AsyncClient, db: AsyncSession
) -> None:
    await attempt(client, UNKNOWN)
    keys = (await db.scalars(select(RateLimit.key))).all()
    assert keys
    assert not any("nobody" in key for key in keys)


async def test_sign_out_ends_the_session_on_the_server(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_person(db)
    here = cookie(await attempt(client, password=PASSWORD)).value
    elsewhere = cookie(await attempt(client, password=PASSWORD)).value
    client.cookies.clear()

    no_token = await client.post(
        "/api/auth/sign-out", headers=as_browser(here) | ORIGIN
    )
    assert no_token.status_code == 403
    response = await client.post(
        "/api/auth/sign-out",
        headers=as_browser(here) | ORIGIN | {"X-CSRF-Token": csrf.token_for(here)},
    )
    assert response.status_code == 204
    assert cookie(response).value == ""
    assert int(cookie(response)["max-age"]) == 0

    for path in ("/api/me", "/api/session"):
        assert (await client.get(path, headers=as_browser(here))).status_code == 401
    # Another browser of the same person stays signed in.
    assert (
        await client.get("/api/me", headers=as_browser(elsewhere))
    ).status_code == 200


async def test_a_session_ends_after_30_days(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_person(db)
    token = cookie(await attempt(client, password=PASSWORD)).value
    client.cookies.clear()
    await pass_time(db, timedelta(days=30) - MINUTE)
    assert (await client.get("/api/me", headers=as_browser(token))).status_code == 200
    await pass_time(db, MINUTE)
    assert (await client.get("/api/me", headers=as_browser(token))).status_code == 401


@pytest.mark.parametrize("origin", [None, "https://evil.example", "null"])
async def test_a_wrong_origin_is_refused(
    client: AsyncClient, db: AsyncSession, origin: str | None
) -> None:
    await add_person(db)
    response = await client.post(
        "/api/auth/sign-in",
        json={"email": EMAIL, "password": PASSWORD},
        headers={"Origin": origin} if origin else {},
    )
    assert response.status_code == 403
    assert response.json()["code"] == "wrong_origin"
    assert "set-cookie" not in response.headers
    assert (await db.scalars(select(Session))).all() == []


async def test_a_suspended_account_can_sign_in(
    client: AsyncClient, db: AsyncSession
) -> None:
    user = await add_person(db)
    user.suspended_at = func.now()
    await db.commit()
    assert (await attempt(client, password=PASSWORD)).status_code == 204


def test_passwords_are_stored_as_argon2_hashes() -> None:
    first, second = (passwords.hash_password(PASSWORD) for _ in range(2))
    assert first.startswith("$argon2id$")
    assert first != second


async def test_the_sample_accounts_can_sign_in(
    client: AsyncClient, db: AsyncSession
) -> None:
    # An account from before the sample data had passwords gets one too.
    db.add(User(email="priya@example.com", display_name="Priya Raman"))
    await db.commit()
    for command in ("bin/sample-data", "bin/sample-admin"):
        assert run(command, env=dict(os.environ)).returncode == 0
    for email, is_admin in (
        ("priya@example.com", False),
        ("theo@example.com", False),
        ("admin@example.com", True),
    ):
        response = await attempt(client, email, "sample-password")
        assert response.status_code == 204, email
        session = await client.get(
            "/api/session", headers=as_browser(cookie(response).value)
        )
        assert session.json()["is_admin"] is is_admin


async def test_the_sample_admin_is_made_once_and_never_in_production(
    db: AsyncSession,
) -> None:
    async def admins() -> list[tuple[object, ...]]:
        await db.rollback()
        rows = await db.execute(select(User.id, User.email, User.password_hash))
        return [tuple(row) for row in rows]

    env = dict(os.environ)
    refused = run("bin/sample-admin", env=env | {"APP_ENV": "production"})
    assert refused.returncode != 0
    assert "only on a developer's computer" in refused.stderr
    assert await admins() == []

    assert run("bin/sample-admin", env=env).returncode == 0
    made = await admins()
    assert len(made) == 1
    assert run("bin/sample-admin", env=env).returncode == 0
    assert await admins() == made
