"""Resetting a forgotten password by an emailed link (REQ-1 AC4, AC5, AC7)."""

import asyncio
import os
import re
import statistics
import time
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Any

import httpx
import psycopg
import pytest
from httpx import AsyncClient, Response
from procrastinate.exceptions import ConnectorException
from procrastinate.testing import InMemoryConnector
from psycopg.rows import tuple_row
from psycopg_pool import PoolTimeout
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.types import Message, Receive, Scope, Send

from app import tasks
from app.accounts import csrf, passwords
from app.accounts.rate_limits import count as count_request
from app.db.models import AccountToken, Notification, RateLimit, Session, User
from app.main import app
from app.notify.messages import KINDS
from tests.accounts import test_email_confirmation as confirmations
from tests.accounts.test_sign_in import (
    EMAIL,
    NO_MATCH,
    PASSWORD,
    PAUSED,
    UNKNOWN,
    add_person,
    answer,
    attempt,
)
from tests.notify.conftest import Postmark
from tests.support.accounts import sign_in
from tests.support.rows import every_row
from tests.support.servers import run
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

PATH = "/api/password-resets"
VISITOR = {"Origin": f"http://{os.environ['APP_HOST']}"}
TOKEN = "the-token-of-a-reset-link"
NEW = "a new long password"
HOUR = timedelta(hours=1)

ON_ITS_WAY = (
    200,
    {"message": "If that email has an account, a reset link is on its way."},
)
EXPIRED = (410, {"code": "reset_expired", "message": "This link has expired"})
TOO_SHORT = "Use at least 12 characters."
DIFFERENT = "The passwords don't match."


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_person(db)


async def add_link(
    db: AsyncSession, user: User, token: str = TOKEN, lasts: timedelta = HOUR
) -> None:
    """A reset link whose email has gone out."""
    await confirmations.add_link(db, user, token, lasts, "reset_password")


async def ask(
    client: AsyncClient, email: str = EMAIL, headers: dict[str, str] = VISITOR
) -> Response:
    return await client.post(PATH, json={"email": email}, headers=headers)


async def check(
    client: AsyncClient, token: str = TOKEN, headers: dict[str, str] = VISITOR
) -> Response:
    return await client.post(f"{PATH}/check", json={"token": token}, headers=headers)


async def complete(
    client: AsyncClient,
    token: str = TOKEN,
    password: str = NEW,
    again: str | None = None,
    headers: dict[str, str] = VISITOR,
) -> Response:
    return await client.post(
        f"{PATH}/complete",
        json={
            "token": token,
            "password": password,
            "password_again": password if again is None else again,
        },
        headers=headers,
    )


async def emailed_token(sessions: Sessions, postmark: Postmark) -> str:
    """Sends what is waiting, and returns the token in the newest email."""
    await run_tasks(sessions, sweep=True)
    found = re.findall(
        r"/reset-password\?token=([\w-]+)", postmark.messages[-1]["TextBody"]
    )
    return str(found[0])


async def count(db: AsyncSession, table: type[Notification | Session]) -> int:
    await db.rollback()
    return await db.scalar(select(func.count()).select_from(table)) or 0


async def test_a_person_asks_opens_the_link_and_signs_in_with_the_new_password(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    priya: User,
) -> None:
    # An email matches in any letter case, as at sign-in.
    assert answer(await ask(client, EMAIL.upper())) == ON_ITS_WAY
    token = await emailed_token(sessions, postmark)
    (message,) = postmark.messages
    assert message["To"] == EMAIL
    assert message["Subject"] == "Reset your password"
    link = f"http://{os.environ['APP_HOST']}/reset-password?token={token}"
    assert f"Choose a new password: {link}" in message["TextBody"]
    assert link in message["HtmlBody"]
    assert token not in str(await every_row(db))

    # Opening the link does not use it up.
    for _ in range(2):
        assert (await check(client, token)).status_code == 204
    saved = await complete(client, token)
    assert (saved.status_code, saved.content) == (204, b"")
    # It leads to sign-in, not to a session.
    assert "set-cookie" not in saved.headers

    assert (await attempt(client, password=NEW)).status_code == 204
    assert answer(await attempt(client, password=PASSWORD)) == NO_MATCH


async def test_asking_starts_the_email_at_once(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue):
        assert answer(await ask(client)) == ON_ITS_WAY
    asked = (await db.scalars(select(Notification.id))).one()
    assert [(job["task_name"], job["args"]) for job in queue.jobs.values()] == [
        ("send_notification", {"notification_id": asked})
    ]


async def test_the_email_says_what_the_mockup_says(
    db: AsyncSession, priya: User
) -> None:
    row = AccountToken(
        kind="reset_password", user_id=priya.id, expires_at=func.now() + HOUR
    )
    db.add(row)
    await db.flush()
    kind = KINDS["password_reset"]
    # It is always sent (REQ-7 AC4).
    assert kind.turn_off is None
    email = await kind.write(
        db, Notification(kind="password_reset", user_id=priya.id, subject_id=row.id)
    )
    assert (email.subject, email.heading) == ("Reset your password",) * 2
    assert email.paragraphs == ("Choose a new password with this link.",)
    assert email.button == "Choose a new password"
    assert email.note == (
        "This link works once, for 1 hour. If you didn't ask for it, ignore this email."
    )


async def test_an_email_with_no_account_gets_the_same_answer_and_no_email(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    theo = await add_person(db, "Theo Lind")
    theo.deleted_at = func.now()
    await db.commit()
    before = await every_row(db)
    unknown = [await ask(client, email) for email in (UNKNOWN, theo.email or "")]
    assert await every_row(db) == before

    known = await ask(client)
    assert await count(db, Notification) == 1
    known.headers.pop("X-Request-ID")
    for response in unknown:
        response.headers.pop("X-Request-ID")
        assert answer(response) == answer(known) == ON_ITS_WAY
        assert response.headers == known.headers


@pytest.mark.parametrize("email", ["", "priya", "a\0b@example.com"])
async def test_a_malformed_email_gets_its_message(
    email: str, client: AsyncClient
) -> None:
    response = await ask(client, email)
    assert response.status_code == 422
    assert response.json()["fields"] == {
        "email": "Enter an email like name@example.com."
    }


async def test_a_used_link_has_expired(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    await add_link(db, priya)
    assert (await complete(client)).status_code == 204
    before = await every_row(db)
    assert answer(await check(client)) == EXPIRED
    assert answer(await complete(client, password="yet another one")) == EXPIRED
    assert await every_row(db) == before


async def test_a_link_lasts_1_hour_from_the_request(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    await ask(client)
    link = (await db.scalars(select(AccountToken))).one()
    assert link.expires_at - link.created_at == HOUR

    await add_link(db, priya, "late", timedelta(0))
    before = await every_row(db)
    assert answer(await check(client, "late")) == EXPIRED
    assert answer(await complete(client, "late")) == EXPIRED
    assert await every_row(db) == before

    await db.refresh(priya)
    await add_link(db, priya, "in time", timedelta(minutes=1))
    assert (await check(client, "in time")).status_code == 204
    assert (await complete(client, "in time")).status_code == 204


@pytest.mark.parametrize("token", ["", "made-up", "a\0b", "é", "a confirmation link"])
async def test_a_made_up_link_has_expired(
    token: str, client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    # A link of another kind, and one whose email has not gone out yet.
    await confirmations.add_link(db, priya, "a confirmation link")
    await ask(client)
    before = await every_row(db)
    assert answer(await check(client, token)) == EXPIRED
    assert answer(await complete(client, token)) == EXPIRED
    assert await every_row(db) == before


async def test_a_deleted_accounts_link_has_expired(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    await add_link(db, priya)
    priya.email, priya.display_name, priya.deleted_at = None, None, func.now()
    await db.commit()
    before = await every_row(db)
    assert answer(await check(client)) == EXPIRED
    assert answer(await complete(client)) == EXPIRED
    assert await every_row(db) == before


async def test_one_link_sent_twice_at_the_same_moment_works_once(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    for number in range(3):
        link = f"link {number}"
        await add_link(db, priya, link)
        typed = [f"{side} password {number}" for side in ("the left", "the right")]
        answers = await asyncio.gather(
            *(complete(client, link, password) for password in typed)
        )
        assert sorted(each.status_code for each in answers) == [204, 410]
        # The password saved is the one whose request was told so.
        for password, response in zip(typed, answers, strict=True):
            works = (await attempt(client, password=password)).status_code == 204
            assert works == (response.status_code == 204)


async def test_a_reset_ends_the_accounts_other_reset_links(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    priya: User,
) -> None:
    theo = await add_person(db, "Theo Lind")
    await add_link(db, priya)
    await add_link(db, priya, "an earlier link")
    await add_link(db, theo, "theo's link")
    await confirmations.add_link(db, priya, "a confirmation link")
    # One whose email goes out after the reset.
    await ask(client)
    assert (await complete(client)).status_code == 204
    late = await emailed_token(sessions, postmark)
    for token in ("an earlier link", late):
        assert answer(await complete(client, token)) == EXPIRED
    assert (await check(client, "theo's link")).status_code == 204
    confirmed = await confirmations.confirm(client, "a confirmation link")
    assert confirmed.status_code == 204


@pytest.mark.parametrize(
    ("password", "again", "fields"),
    [
        ("a" * 11, "a" * 11, {"password": TOO_SHORT}),
        ("a" * 129, "a" * 129, {"password": TOO_SHORT}),
        ("a" * 12, "a" * 13, {"password_again": DIFFERENT}),
        ("a" * 11, "b" * 11, {"password": TOO_SHORT, "password_again": DIFFERENT}),
        ("", "", {"password": TOO_SHORT, "password_again": DIFFERENT}),
    ],
)
async def test_a_wrong_password_gets_its_message_and_the_link_still_works(
    password: str,
    again: str,
    fields: dict[str, str],
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
) -> None:
    await add_link(db, priya)
    before = await every_row(db)
    response = await complete(client, password=password, again=again)
    assert response.status_code == 422
    assert response.json()["fields"] == fields
    assert await every_row(db) == before
    assert (await complete(client)).status_code == 204


@pytest.mark.parametrize("length", [12, 128])
async def test_the_shortest_and_longest_passwords_work(
    length: int, client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    await add_link(db, priya)
    assert (await complete(client, password="a" * length)).status_code == 204
    assert (await attempt(client, password="a" * length)).status_code == 204


async def test_a_reset_ends_every_session_of_the_account(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    theo = await add_person(db, "Theo Lind")
    two = [await sign_in(db, priya) for _ in range(2)]
    other = await sign_in(db, theo)
    for headers in (*two, other):
        assert (await client.get("/api/me", headers=headers)).status_code == 200
    await add_link(db, priya)
    assert (await complete(client)).status_code == 204
    for headers in two:
        for path in ("/api/me", "/api/session"):
            assert (await client.get(path, headers=headers)).status_code == 401
    assert (await client.get("/api/me", headers=other)).status_code == 200


async def test_a_sign_in_with_the_old_password_cannot_outlast_the_reset(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await add_link(db, priya)
    really_matches = passwords.matches

    async def matches(password: str, password_hash: str | None) -> bool:
        """The reset completes just after the old password was found right."""
        right = await really_matches(password, password_hash)
        assert (await complete(client)).status_code == 204
        return right

    with monkeypatch.context() as patch:
        patch.setattr(passwords, "matches", matches)
        assert answer(await attempt(client, password=PASSWORD)) == NO_MATCH
    assert await count(db, Session) == 0


async def test_a_reset_ends_a_sign_in_pause(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    await add_person(db, "Theo Lind")
    theos = "theo.lind@example.com"
    # As one typed at sign-up, whose letter case is kept.
    priya.email = "Priya.Raman@example.com"
    await db.commit()
    for _ in range(5):
        await attempt(client)
        await attempt(client, theos)
    assert answer(await attempt(client, password=PASSWORD)) == PAUSED

    await add_link(db, priya)
    assert (await complete(client)).status_code == 204
    assert (await attempt(client, password=NEW)).status_code == 204
    # The wrong tries from before no longer count.
    answers = [answer(await attempt(client)) for _ in range(6)]
    assert answers == [NO_MATCH] * 5 + [PAUSED]
    assert answer(await attempt(client, theos, PASSWORD)) == PAUSED


async def test_the_first_admin_sets_a_password(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, postmark: Postmark
) -> None:
    command = ("uv", "run", "--directory", "api", "python", "-m", "app.seed")
    seeded = run(*command, "--name", "Dana Whitfield", env=dict(os.environ))
    assert seeded.returncode == 0
    admin = os.environ["ADMIN_EMAIL"]
    assert (await db.scalars(select(User))).one().password_hash is None

    assert answer(await ask(client, admin)) == ON_ITS_WAY
    token = await emailed_token(sessions, postmark)
    assert (await complete(client, token)).status_code == 204
    assert (await attempt(client, admin, NEW)).status_code == 204


async def test_an_account_gets_at_most_5_links_an_hour_and_the_answer_hides_it(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    for sent in (1, 2, 3, 4, 5, 5):
        assert answer(await ask(client)) == ON_ITS_WAY
        assert await count(db, Notification) == sent
    await db.execute(
        update(RateLimit).values(window_started_at=RateLimit.window_started_at - HOUR)
    )
    await db.commit()
    assert answer(await ask(client)) == ON_ITS_WAY
    assert await count(db, Notification) == 6


async def test_someone_signed_in_can_reset_with_their_sessions_token(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    await add_link(db, priya)
    session = await sign_in(db, priya)
    token = csrf.token_for(session["Cookie"].partition("=")[2])
    headers = VISITOR | session | {"X-CSRF-Token": token}
    assert answer(await ask(client, headers=headers)) == ON_ITS_WAY
    assert (await check(client, headers=headers)).status_code == 204
    assert (await complete(client, headers=headers)).status_code == 204


async def test_a_request_from_another_site_is_refused(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    await add_link(db, priya)
    session = await sign_in(db, priya)
    before = await every_row(db)
    for headers in (
        {"Origin": "https://evil.example"},
        VISITOR | session | {"X-CSRF-Token": "wrong"},
    ):
        for send in (ask, check, complete):
            assert (await send(client, headers=headers)).status_code == 403
    assert await every_row(db) == before


class SlowQueue(InMemoryConnector):
    """A queue that takes a second to open, each time."""

    async def open_async(self, pool: object = None) -> None:
        await asyncio.sleep(1)


class ShutQueue(InMemoryConnector):
    """A queue that cannot be opened."""

    async def open_async(self, pool: object = None) -> None:
        raise PoolTimeout("failed on purpose")


class RefusingQueue(InMemoryConnector):
    """A queue that opens and then takes no job."""

    async def defer_jobs_all(self, **_given: object) -> list[dict[str, object]]:
        raise ConnectorException("failed on purpose")


async def seconds_to_answer(email: str) -> float:
    """From sending the request to the last of its answer. Work the app does after that is left out,
    as a browser does not wait for it."""
    answered = 0.0

    async def noting(scope: Scope, receive: Receive, send: Send) -> None:
        async def note(message: Message) -> None:
            nonlocal answered
            await send(message)
            answered = time.perf_counter()

        await app(scope, receive, note)

    async with AsyncClient(
        transport=httpx.ASGITransport(app=noting), base_url="http://test"
    ) as browser:
        started = time.perf_counter()
        assert answer(await ask(browser, email)) == ON_ITS_WAY
        return answered - started


async def test_the_time_an_answer_takes_hides_whether_an_email_has_an_account(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    theo = await add_person(db, "Theo Lind")
    # Theo has had their 5 links.
    db.add(
        RateLimit(
            key=f"reset_password:{theo.id}", window_started_at=func.now(), count=5
        )
    )
    await db.commit()

    async def count_slowly(*args: Any) -> bool:
        """Only an email with an account is counted. This makes the difference plain."""
        await asyncio.sleep(0.1)
        return await count_request(*args)

    monkeypatch.setattr("app.accounts.rate_limits.count", count_slowly)
    await ask(client, UNKNOWN)  # The first request also opens a database connection.

    taken: dict[str, list[float]] = {
        EMAIL: [],
        "theo.lind@example.com": [],
        UNKNOWN: [],
    }
    with tasks.app.replace_connector(SlowQueue()):
        for _ in range(3):
            for email, times in taken.items():
                times.append(await seconds_to_answer(email))
    # Priya's were sent, and Theo's were not.
    assert await count(db, Notification) == 3
    medians = [statistics.median(times) for times in taken.values()]
    assert max(medians) - min(medians) < 0.05, taken


@pytest.mark.parametrize("queue", [ShutQueue, RefusingQueue])
async def test_a_queue_that_fails_changes_no_answer_and_the_sweep_sends_the_email(
    queue: type[InMemoryConnector],
    client: AsyncClient,
    sessions: Sessions,
    postmark: Postmark,
    priya: User,
    capsys: pytest.CaptureFixture[str],
) -> None:
    with tasks.app.replace_connector(queue()):
        assert answer(await ask(client)) == ON_ITS_WAY
        assert answer(await ask(client, UNKNOWN)) == ON_ITS_WAY
    # Only a line at the error level goes to Sentry.
    written = capsys.readouterr().out
    assert written.count('"level": "error"') == 1
    assert EMAIL not in written

    token = await emailed_token(sessions, postmark)
    assert [message["To"] for message in postmark.messages] == [EMAIL]
    assert (await check(client, token)).status_code == 204


class TimedQueue(InMemoryConnector):
    """A queue that notes when it last did anything."""

    opening = 0.0
    last = 0.0

    async def open_async(self, pool: object = None) -> None:
        try:
            await asyncio.sleep(self.opening)
        finally:
            self.last = time.perf_counter()

    async def defer_jobs_all(self, *args: Any, **given: Any) -> Any:
        self.last = time.perf_counter()
        return await super().defer_jobs_all(*args, **given)


class StuckQueue(TimedQueue):
    """A queue that takes longer to open than an answer takes."""

    opening = 2.0


@pytest.mark.parametrize(("queue", "jobs"), [(TimedQueue, 1), (StuckQueue, 0)])
async def test_the_queue_is_left_alone_once_the_answer_is_sent(
    queue: type[TimedQueue], jobs: int, client: AsyncClient, priya: User
) -> None:
    """Only an email with an account is queued. Work after the answer would slow the next request,
    which shows that it has one."""
    connector = queue()
    with tasks.app.replace_connector(connector):
        started = time.perf_counter()
        took = await seconds_to_answer(EMAIL)
    assert len(connector.jobs) == jobs
    assert 0 < connector.last - started < took


@pytest.fixture
def ran(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The first word of everything the app sends PostgreSQL, for its own rows and for the queue."""
    words: list[str] = []
    really_execute = psycopg.AsyncCursor.execute
    really_command = psycopg.AsyncConnection._exec_command

    def note(query: object) -> None:
        sent = query.decode() if isinstance(query, bytes) else str(query)
        words.append((sent.split() or ["nothing"])[0].upper())

    async def execute(cursor: Any, query: Any, *args: Any, **given: Any) -> Any:
        note(query)
        return await really_execute(cursor, query, *args, **given)

    def command(connection: Any, query: Any, *args: Any, **given: Any) -> Any:
        note(query)
        return really_command(connection, query, *args, **given)

    monkeypatch.setattr(psycopg.AsyncCursor, "execute", execute)
    monkeypatch.setattr(psycopg.AsyncConnection, "_exec_command", command)
    return words


async def test_every_email_costs_the_database_and_the_queue_the_same_work(
    client: AsyncClient, db: AsyncSession, priya: User, ran: list[str]
) -> None:
    """Other requests are slowed by this work, so their times would show a difference."""
    theo = await add_person(db, "Theo Lind")
    theos = "theo.lind@example.com"
    # Theo has had their 5 links.
    db.add(
        RateLimit(
            key=f"reset_password:{theo.id}", window_started_at=func.now(), count=5
        )
    )
    # Jobs left by other tests, which can have the same notification's ID.
    await (await db.connection()).exec_driver_sql("DELETE FROM procrastinate_jobs")
    await db.commit()
    await ask(client, UNKNOWN)  # The first request also opens the connections.

    work: dict[str, list[str]] = {}
    saved: dict[str, tuple[int, ...]] = {}
    tables = ("account_tokens", "notifications", "rate_limits", "procrastinate_jobs")
    for email in (EMAIL, theos, UNKNOWN):
        before = [await rows_in(db, table) for table in tables]
        ran.clear()
        assert await seconds_to_answer(email) > 0.49
        work[email] = ran.copy()
        after = [await rows_in(db, table) for table in tables]
        saved[email] = tuple(new - old for new, old in zip(after, before, strict=True))

    assert work[theos] == work[EMAIL]
    assert work[UNKNOWN] == work[EMAIL]
    # One for the count, one for the link and its notification, and one for the job.
    assert work[EMAIL].count("COMMIT") == 3
    assert saved == {EMAIL: (1, 1, 1, 1), theos: (0,) * 4, UNKNOWN: (0,) * 4}


async def rows_in(db: AsyncSession, table: str) -> int:
    await db.rollback()
    connection = await db.connection()
    found = await connection.exec_driver_sql(f"SELECT count(*) FROM {table}")
    return int(found.scalar_one())


async def test_the_worker_leaves_the_email_until_well_after_the_answer(
    client: AsyncClient, db: AsyncSession, priya: User
) -> None:
    """Sending it slows other requests too, and only an email with an account is sent one."""
    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue):
        await ask(client)
    answered = await db.scalar(select(func.clock_timestamp()))
    (job,) = queue.jobs.values()
    assert answered and job["scheduled_at"]
    assert timedelta(0) < job["scheduled_at"] - answered < timedelta(seconds=1)


@pytest.fixture
async def finished_jobs(db: AsyncSession) -> AsyncIterator[None]:
    """Many finished jobs, as the worker keeps every one."""
    connection = await db.connection()
    # The same table is used by every test, so nothing is left in it.
    empty = "TRUNCATE procrastinate_jobs CASCADE"
    await connection.exec_driver_sql(empty)
    await connection.exec_driver_sql(
        "INSERT INTO procrastinate_jobs (queue_name, task_name, queueing_lock, status)"
        " SELECT 'default', 'sweep', 'sweep', 'succeeded' FROM generate_series(1, 20000)"
    )
    await connection.exec_driver_sql("ANALYZE procrastinate_jobs")
    await db.commit()
    yield
    await db.rollback()
    await (await db.connection()).exec_driver_sql(empty)
    await db.commit()


async def test_deleting_an_unwanted_job_does_not_read_every_finished_job(
    client: AsyncClient,
    priya: User,
    finished_jobs: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only an email with no account, or past its limit, has its job deleted. Reading the whole table
    for that would slow the requests beside it, and more each day."""
    plans: list[str] = []
    really_execute = psycopg.AsyncCursor.execute

    async def execute(cursor: Any, query: Any, *args: Any, **given: Any) -> Any:
        if "DELETE FROM procrastinate_jobs" in str(query):
            async with cursor.connection.cursor(row_factory=tuple_row) as other:
                await really_execute(other, f"EXPLAIN {query}", *args)
                plans.append("\n".join([line for (line,) in await other.fetchall()]))
        return await really_execute(cursor, query, *args, **given)

    monkeypatch.setattr(psycopg.AsyncCursor, "execute", execute)
    assert answer(await ask(client, UNKNOWN)) == ON_ITS_WAY
    (plan,) = plans
    assert "Index Scan" in plan, plan
    assert "Seq Scan" not in plan, plan
