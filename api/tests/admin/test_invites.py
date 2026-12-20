"""An admin invites a person (REQ-1 AC1, REQ-11 AC1, AC3 and AC7, REQ-16 AC2)."""

import asyncio
import hashlib
import os
import re
from datetime import datetime, timedelta

import pytest
from httpx import AsyncClient, Response
from procrastinate.testing import InMemoryConnector
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks
from app.accounts import csrf
from app.db.models import AdminAction, Invite, Notification, RateLimit, User
from app.notify.messages import KINDS
from tests.notify.conftest import Postmark
from tests.support.accounts import add_user, sign_in
from tests.support.rows import every_row
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

PATH = "/api/admin/invites"
EMAIL = "marcus.oyelaran@example.com"
DAY = timedelta(days=1)

BAD_EMAIL = "Enter an email like name@example.com."
HAS_ACCOUNT = "That person already has an account."
TOO_MANY = {
    "code": "too_many_invites",
    "message": "You've sent 20 invites today. Try again tomorrow.",
}


async def browser(db: AsyncSession, user: User) -> dict[str, str]:
    """The headers of the app's own page, with this person signed in."""
    headers = await sign_in(db, user)
    token = headers["Cookie"].partition("=")[2]
    return {
        **headers,
        "Origin": f"http://{os.environ['APP_HOST']}",
        "X-CSRF-Token": csrf.token_for(token),
    }


async def add_admin(db: AsyncSession, name: str = "Dana Whitfield") -> User:
    user = await add_user(db, name)
    user.is_admin = True
    await db.commit()
    return user


@pytest.fixture
async def admin(db: AsyncSession) -> dict[str, str]:
    return await browser(db, await add_admin(db))


async def send(
    client: AsyncClient, headers: dict[str, str], email: object = EMAIL
) -> Response:
    return await client.post(PATH, json={"email": email}, headers=headers)


async def pass_time(db: AsyncSession, passed: timedelta) -> None:
    """Moves what the app has recorded into the past. Lines of the admin log cannot change."""
    await db.execute(
        update(Invite).values(
            created_at=Invite.created_at - passed, expires_at=Invite.expires_at - passed
        )
    )
    await db.execute(
        update(RateLimit).values(window_started_at=RateLimit.window_started_at - passed)
    )
    await db.commit()


async def read_invite(db: AsyncSession) -> Invite:
    await db.rollback()
    return (
        await db.scalars(select(Invite).execution_options(populate_existing=True))
    ).one()


async def test_an_invite_sends_one_email_with_a_link(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    response = await send(client, admin)
    assert response.status_code == 201
    made = await read_invite(db)
    assert response.json()["email"] == made.email == EMAIL
    assert datetime.fromisoformat(response.json()["expires_at"]) == made.expires_at
    assert made.expires_at - made.created_at == timedelta(days=7)
    assert made.used_at is None
    assert (await db.scalars(select(AdminAction))).one().id == made.admin_action_id

    for _ in range(2):
        await run_tasks(sessions, sweep=True)
    (message,) = postmark.messages
    assert message["To"] == EMAIL
    assert message["Subject"] == "You're invited to Lotline"
    (link,) = re.findall(r"Create your account: (\S+)", message["TextBody"])
    origin, _, token = link.partition("/join?token=")
    assert origin == f"http://{os.environ['APP_HOST']}"
    assert link in message["HtmlBody"]
    made = await read_invite(db)
    assert made.token_hash == hashlib.sha256(token.encode()).hexdigest()
    assert token not in str(await every_row(db))


async def test_the_request_starts_the_email(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue):
        assert (await send(client, admin)).status_code == 201
    asked = (await db.scalars(select(Notification))).one()
    assert [(job["task_name"], job["args"]) for job in queue.jobs.values()] == [
        ("send_notification", {"notification_id": asked.id})
    ]


@pytest.mark.parametrize(
    ("expires_at", "note"),
    [
        (
            "2026-12-26T14:40:00+00:00",
            "This link works once and expires Dec 26, 9:40 AM EST.",
        ),
        (
            "2027-07-04T16:05:00+00:00",
            "This link works once and expires Jul 4, 12:05 PM EDT.",
        ),
    ],
)
async def test_the_email_says_when_the_link_expires(
    db: AsyncSession, expires_at: str, note: str
) -> None:
    action = AdminAction(admin_id=(await add_admin(db)).id, action="invite")
    db.add(action)
    await db.flush()
    row = Invite(
        email=EMAIL,
        admin_action_id=action.id,
        expires_at=datetime.fromisoformat(expires_at),
    )
    db.add(row)
    await db.flush()
    kind = KINDS["invite"]
    # An invite is always sent (REQ-7 AC4).
    assert kind.turn_off is None
    email = await kind.write(
        db, Notification(kind="invite", invite_id=row.id, subject_id=row.id)
    )
    assert email.heading == "You're invited to Lotline"
    assert email.paragraphs == (
        "Bid and sell in auctions that end fairly and that anyone can check.",
    )
    assert email.note == note


@pytest.mark.parametrize(
    "email",
    ["", " ", "marcus", "marcus@", "marcus@example", "a b@example.com", None]
    + ["a\0b@example.com", f"{'a' * 250}@example.com"],
)
async def test_an_empty_or_malformed_email_is_refused(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str], email: object
) -> None:
    before = await every_row(db)
    response = await send(client, admin, email)
    assert response.status_code == 422
    assert response.json()["fields"] == {"email": BAD_EMAIL}
    assert await every_row(db) == before


@pytest.mark.parametrize(
    "email", ["priya.raman@example.com", "PRIYA.Raman@Example.COM"]
)
async def test_an_email_with_an_account_is_refused(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str], email: str
) -> None:
    await add_user(db, "Priya Raman")
    before = await every_row(db)
    response = await send(client, admin, email)
    assert response.status_code == 409
    assert response.json() == {
        "code": "has_account",
        "message": HAS_ACCOUNT,
        "fields": {"email": HAS_ACCOUNT},
    }
    assert await every_row(db) == before


async def test_the_21st_invite_in_a_day_is_refused(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    other = await browser(db, await add_admin(db, "Omar Haddad"))
    for number in range(20):
        # A refused invite is not a sent one, so it does not count.
        assert (await send(client, admin, "marcus@")).status_code == 422
        assert (await send(client, admin, "omar.haddad@example.com")).status_code == 409
        assert (
            await send(client, admin, f"guest{number}@example.com")
        ).status_code == 201
    before = await every_row(db)
    response = await send(client, admin, "guest20@example.com")
    assert (response.status_code, response.json()) == (429, TOO_MANY)
    assert await every_row(db) == before
    await run_tasks(sessions, sweep=True)
    assert sorted(message["To"] for message in postmark.messages) == sorted(
        f"guest{number}@example.com" for number in range(20)
    )

    # Each admin has their own 20, and has them again a day later.
    assert (await send(client, other, "guest20@example.com")).status_code == 201
    await pass_time(db, DAY - timedelta(minutes=1))
    assert (await send(client, admin, "guest21@example.com")).status_code == 429
    await pass_time(db, timedelta(minutes=1))
    assert (await send(client, admin, "guest21@example.com")).status_code == 201


async def test_invites_at_the_same_moment_do_not_get_round_the_limit(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    answers = await asyncio.gather(
        *(send(client, admin, f"guest{number}@example.com") for number in range(25))
    )
    assert sorted(answer.status_code for answer in answers) == [201] * 20 + [429] * 5
    assert await db.scalar(select(func.count()).select_from(Invite)) == 20


async def test_only_an_admin_can_invite(client: AsyncClient, db: AsyncSession) -> None:
    visitor = {"Origin": f"http://{os.environ['APP_HOST']}"}
    ordinary = await browser(db, await add_user(db, "Theo Lind"))
    suspended_admin = await add_admin(db, "Omar Haddad")
    suspended_admin.suspended_at = func.now()
    await db.commit()
    suspended = await browser(db, suspended_admin)
    before = await every_row(db)
    for headers, status, code in (
        (visitor, 401, "not_signed_in"),
        (ordinary, 403, "not_admin"),
        (suspended, 403, "account_suspended"),
    ):
        # They learn nothing about who has an account.
        for email in (EMAIL, "theo.lind@example.com", "marcus@"):
            response = await send(client, headers, email)
            assert (response.status_code, response.json()["code"]) == (status, code)
    assert await every_row(db) == before


async def test_an_invite_from_another_site_is_refused(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    before = await every_row(db)
    for changed in ({"Origin": "https://evil.example"}, {"X-CSRF-Token": "wrong"}):
        assert (await send(client, admin | changed)).status_code == 403
    assert await every_row(db) == before


async def test_the_address_is_erased_after_7_days(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    await send(client, admin)
    await run_tasks(sessions, sweep=True)
    await pass_time(db, 7 * DAY - timedelta(minutes=1))
    await run_tasks(sessions, sweep=True)
    waiting = await read_invite(db)
    assert waiting.email == EMAIL
    assert waiting.token_hash

    await pass_time(db, timedelta(minutes=1))
    for _ in range(2):
        await run_tasks(sessions, sweep=True)
        expired = await read_invite(db)
        assert expired.email is None
        # No link leads to it any more, and its time is over.
        assert expired.token_hash is None
        assert expired.expires_at <= (await db.scalars(select(func.now()))).one()
        assert EMAIL not in str(await every_row(db))
    assert len(postmark.messages) == 1


async def test_an_invite_that_expired_unsent_is_never_sent(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    postmark.answer(422, '{"ErrorCode": 300}')
    await send(client, admin)
    await run_tasks(sessions, sweep=True)
    tried = len(postmark.messages)
    assert tried
    await pass_time(db, 7 * DAY)
    postmark.accept()
    for _ in range(2):
        await run_tasks(sessions, sweep=True)
    assert len(postmark.messages) == tried
    expired = await read_invite(db)
    assert (expired.email, expired.token_hash) == (None, None)


async def test_the_admin_log_holds_no_email_or_name(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    await send(client, admin)
    made = await read_invite(db)
    columns = AdminAction.__table__.columns
    row = (await db.execute(select(*columns))).one()
    who = await db.scalar(select(User.id).where(User.is_admin))
    assert row._asdict() == {
        "id": made.admin_action_id,
        "admin_id": who,
        "action": "invite",
        "user_id": None,
        "listing_id": None,
        "rating_id": None,
        "reason": None,
        "created_at": row.created_at,
    }
