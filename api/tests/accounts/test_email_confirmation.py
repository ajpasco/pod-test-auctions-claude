"""Confirming an email address (REQ-1 AC3)."""

import asyncio
import hashlib
import os
import re
from collections.abc import AsyncIterator
from datetime import timedelta
from http.cookies import SimpleCookie

import pytest
from fastapi.routing import iter_route_contexts
from httpx import AsyncClient, Response
from procrastinate.testing import InMemoryConnector
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks
from app.accounts import csrf
from app.db.models import AccountToken, Notification, RateLimit, User
from app.dependencies import require_confirmed_email
from app.main import app as lotline
from app.notify.messages import KINDS
from tests.accounts.test_sign_up import add_invite, join
from tests.notify.conftest import Postmark
from tests.support import checks_app
from tests.support.accounts import add_user, sign_in
from tests.support.rows import every_row
from tests.support.tasks import run_tasks
from tests.test_route_access import calls

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

PATH = "/api/email-confirmations"
VISITOR = {"Origin": f"http://{os.environ['APP_HOST']}"}
TOKEN = "the-token-of-a-confirmation-link"
EMAIL = "una.firmed@example.com"
DAY = timedelta(days=1)

EXPIRED = (
    410,
    {
        "code": "confirmation_expired",
        "message": "This confirmation link has been used or has expired.",
    },
)
TOO_MANY = (
    429,
    {
        "code": "too_many_confirmations",
        "message": "You've asked for 5 links in an hour. Try again later.",
    },
)
UNCONFIRMED = (
    403,
    {"code": "email_not_confirmed", "message": "Confirm your email to bid or sell."},
)


def as_browser(session_token: str) -> dict[str, str]:
    """The headers of the app's own page, with this session."""
    return {
        **VISITOR,
        "Cookie": f"lotline_session={session_token}",
        "X-CSRF-Token": csrf.token_for(session_token),
    }


@pytest.fixture
async def una(db: AsyncSession) -> User:
    """Someone who has joined and not confirmed their email."""
    user = await add_user(db, "Una Firmed")
    user.email_confirmed_at = None
    await db.commit()
    return user


@pytest.fixture
async def headers(db: AsyncSession, una: User) -> dict[str, str]:
    return as_browser((await sign_in(db, una))["Cookie"].partition("=")[2])


@pytest.fixture
async def checks(client: AsyncClient) -> AsyncIterator[AsyncClient]:
    """The test-only routes, one of them for confirmed accounts only."""
    async for browser in checks_app.browser():
        yield browser


async def add_link(
    db: AsyncSession,
    user: User,
    token: str = TOKEN,
    lasts: timedelta = DAY,
    kind: str = "confirm_email",
) -> None:
    """A link whose email has gone out."""
    db.add(
        AccountToken(
            kind=kind,
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            user_id=user.id,
            expires_at=func.now() + lasts,
        )
    )
    await db.commit()


async def confirm(
    client: AsyncClient, token: str = TOKEN, headers: dict[str, str] = VISITOR
) -> Response:
    return await client.post(f"{PATH}/complete", json={"token": token}, headers=headers)


async def resend(
    client: AsyncClient, token: str = TOKEN, headers: dict[str, str] = VISITOR
) -> Response:
    return await client.post(f"{PATH}/resend", json={"token": token}, headers=headers)


def answer(response: Response) -> tuple[int, object]:
    return response.status_code, response.json()


async def is_confirmed(db: AsyncSession, user: User) -> bool:
    await db.rollback()
    await db.refresh(user)
    return user.email_confirmed_at is not None


def tokens(postmark: Postmark) -> list[str]:
    """The token in each email sent, the oldest first."""
    return [
        re.findall(r"/confirm-email\?token=([\w-]+)", message["TextBody"])[0]
        for message in postmark.messages
    ]


async def test_joining_emails_a_link_that_confirms_the_address(
    client: AsyncClient,
    checks: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    await add_invite(db)
    joined = await join(client)
    assert joined.status_code == 204
    (header,) = joined.headers.get_list("set-cookie")
    marcus = as_browser(SimpleCookie(header)["lotline_session"].value)
    client.cookies.clear()
    assert answer(await checks.get("/confirmed", headers=marcus)) == UNCONFIRMED

    for _ in range(2):
        await run_tasks(sessions, sweep=True)
    (message,) = postmark.messages
    assert message["To"] == "marcus@example.com"
    assert message["Subject"] == "Confirm your email"
    (link,) = re.findall(r"Confirm email: (\S+)", message["TextBody"])
    origin, _, token = link.partition("/confirm-email?token=")
    assert origin == f"http://{os.environ['APP_HOST']}"
    assert link in message["HtmlBody"]
    assert token not in str(await every_row(db))

    assert (await confirm(client, token, marcus)).status_code == 204
    assert (await checks.get("/confirmed", headers=marcus)).status_code == 200
    session = await client.get("/api/session", headers=marcus)
    assert session.json()["email_confirmed"] is True


async def test_joining_and_send_again_start_the_email_at_once(
    client: AsyncClient, db: AsyncSession, headers: dict[str, str]
) -> None:
    await add_invite(db)
    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue):
        assert (await join(client)).status_code == 204
        client.cookies.clear()
        assert (await client.post(PATH, headers=headers)).status_code == 204
    asked = (await db.scalars(select(Notification.id).order_by(Notification.id))).all()
    assert len(asked) == 2
    assert [(job["task_name"], job["args"]) for job in queue.jobs.values()] == [
        ("send_notification", {"notification_id": each}) for each in asked
    ]


async def test_the_email_says_what_the_mockup_says(db: AsyncSession, una: User) -> None:
    row = AccountToken(
        kind="confirm_email", user_id=una.id, expires_at=func.now() + DAY
    )
    db.add(row)
    await db.flush()
    kind = KINDS["confirm_email"]
    # It is always sent (REQ-7 AC4).
    assert kind.turn_off is None
    email = await kind.write(
        db, Notification(kind="confirm_email", user_id=una.id, subject_id=row.id)
    )
    assert (email.subject, email.heading) == ("Confirm your email",) * 2
    assert email.paragraphs == ("Confirm this address to start bidding and selling.",)
    assert email.button == "Confirm email"
    assert email.note == "This link works for 24 hours."


async def test_a_link_works_once(
    client: AsyncClient, db: AsyncSession, una: User, headers: dict[str, str]
) -> None:
    await add_link(db, una)
    assert (await confirm(client, headers=headers)).status_code == 204
    before = await every_row(db)
    for who in (headers, VISITOR):
        assert answer(await confirm(client, headers=who)) == EXPIRED
    assert await every_row(db) == before


async def test_a_link_lasts_24_hours(
    client: AsyncClient, db: AsyncSession, una: User, headers: dict[str, str]
) -> None:
    assert (await client.post(PATH, headers=headers)).status_code == 204
    link = (await db.scalars(select(AccountToken))).one()
    assert link.expires_at - link.created_at == DAY

    await add_link(db, una, "late", timedelta(0))
    assert answer(await confirm(client, "late")) == EXPIRED
    assert not await is_confirmed(db, una)
    await add_link(db, una, "in time", timedelta(minutes=1))
    assert (await confirm(client, "in time")).status_code == 204
    assert await is_confirmed(db, una)


async def test_one_link_opened_twice_at_the_same_moment_works_once(
    client: AsyncClient, db: AsyncSession, una: User
) -> None:
    for number in range(5):
        await add_link(db, una, f"link {number}")
        answers = await asyncio.gather(
            *(confirm(client, f"link {number}") for _ in range(2))
        )
        assert sorted(each.status_code for each in answers) == [204, 410]


async def test_send_again_emails_a_new_link_that_works(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    una: User,
    headers: dict[str, str],
) -> None:
    for _ in range(2):
        assert (await client.post(PATH, headers=headers)).status_code == 204
        await run_tasks(sessions, sweep=True)
    assert [message["To"] for message in postmark.messages] == [EMAIL, EMAIL]
    first, second = tokens(postmark)
    assert first != second
    assert (await confirm(client, second, headers)).status_code == 204
    assert await is_confirmed(db, una)


@pytest.mark.parametrize("old", ["used", "expired"])
async def test_send_again_from_an_old_link_while_signed_out(
    old: str,
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    una: User,
) -> None:
    await add_link(db, una, lasts=DAY if old == "used" else timedelta(0))
    assert (await confirm(client)).status_code == (204 if old == "used" else 410)

    response = await resend(client)
    assert (response.status_code, response.content) == (204, b"")
    await run_tasks(sessions, sweep=True)
    (message,) = postmark.messages
    assert message["To"] == EMAIL
    assert (await confirm(client, tokens(postmark)[0])).status_code == 204
    assert await is_confirmed(db, una)


@pytest.mark.parametrize("token", ["", "made-up", "a\0b", "é", "a reset link"])
async def test_a_made_up_link_gets_the_same_answers_and_no_email(
    token: str, client: AsyncClient, db: AsyncSession, una: User
) -> None:
    await add_link(db, una, "old", timedelta(0))
    # A link of another kind, and one whose email has not gone out yet.
    await add_link(db, una, "a reset link", kind="reset_password")
    db.add(
        AccountToken(kind="confirm_email", user_id=una.id, expires_at=func.now() + DAY)
    )
    await db.commit()
    before = await every_row(db)
    assert answer(await confirm(client, token)) == EXPIRED
    made_up = await resend(client, token)
    assert await every_row(db) == before

    real = await resend(client, "old")
    assert (made_up.status_code, made_up.content) == (real.status_code, real.content)
    made_up.headers.pop("X-Request-ID")
    real.headers.pop("X-Request-ID")
    assert made_up.headers == real.headers
    assert await every_row(db) != before


async def test_an_unconfirmed_account_is_refused(
    checks: AsyncClient, headers: dict[str, str]
) -> None:
    assert answer(await checks.get("/confirmed", headers=headers)) == UNCONFIRMED


def test_every_endpoint_that_bids_or_sells_needs_a_confirmed_email() -> None:
    checked = {
        route.name
        for route in iter_route_contexts(lotline.routes)
        if require_confirmed_email in calls(getattr(route, "dependant", None))
    }
    assert {
        "place_bid",
        "start_draft",
        "save_draft",
        "publish_draft",
        "add_photo",
        "save_listing",
    } <= checked


async def test_a_browser_with_no_session_confirms_and_stays_signed_out(
    client: AsyncClient, db: AsyncSession, una: User
) -> None:
    await add_link(db, una)
    response = await confirm(client)
    assert (response.status_code, response.content) == (204, b"")
    assert "set-cookie" not in response.headers
    assert await is_confirmed(db, una)


async def test_a_link_confirms_its_own_account_whoever_is_signed_in(
    client: AsyncClient, db: AsyncSession, una: User, headers: dict[str, str]
) -> None:
    omar = await add_user(db, "Omar Haddad")
    omar.email_confirmed_at = None
    await add_link(db, omar)
    assert (await confirm(client, headers=headers)).status_code == 204
    assert await is_confirmed(db, omar)
    assert not await is_confirmed(db, una)


async def test_a_deleted_accounts_link_does_nothing(
    client: AsyncClient, db: AsyncSession, una: User
) -> None:
    await add_link(db, una)
    una.email, una.display_name, una.deleted_at = None, None, func.now()
    await db.commit()
    before = await every_row(db)
    assert answer(await confirm(client)) == EXPIRED
    assert (await resend(client)).status_code == 204
    assert await every_row(db) == before


async def test_an_account_gets_at_most_5_new_links_an_hour(
    client: AsyncClient, db: AsyncSession, una: User, headers: dict[str, str]
) -> None:
    async def sent() -> int:
        await db.rollback()
        return await db.scalar(select(func.count()).select_from(Notification)) or 0

    await add_link(db, una, lasts=timedelta(0))
    for _ in range(3):
        assert (await client.post(PATH, headers=headers)).status_code == 204
    for _ in range(2):
        assert (await resend(client)).status_code == 204
    assert await sent() == 5
    assert answer(await client.post(PATH, headers=headers)) == TOO_MANY
    # An old link does not say so, because a made-up one could not.
    assert (await resend(client)).status_code == 204
    assert await sent() == 5

    await db.execute(
        update(RateLimit).values(
            window_started_at=RateLimit.window_started_at - timedelta(hours=1)
        )
    )
    await db.commit()
    assert (await client.post(PATH, headers=headers)).status_code == 204
    assert await sent() == 6


async def test_only_the_person_reads_where_the_link_went(
    client: AsyncClient, una: User, headers: dict[str, str]
) -> None:
    response = await client.get(PATH, headers=headers)
    assert (response.status_code, response.json()) == (200, {"email": EMAIL})
    assert (await client.get(PATH)).status_code == 401
    assert (await client.post(PATH, headers=VISITOR)).status_code == 401


async def test_a_request_from_another_site_is_refused(
    client: AsyncClient, db: AsyncSession, una: User, headers: dict[str, str]
) -> None:
    await add_link(db, una)
    before = await every_row(db)
    for changed in ({"Origin": "https://evil.example"}, {"X-CSRF-Token": "wrong"}):
        wrong = headers | changed
        assert (await client.post(PATH, headers=wrong)).status_code == 403
        assert (await confirm(client, headers=wrong)).status_code == 403
        assert (await resend(client, headers=wrong)).status_code == 403
    assert await every_row(db) == before
