"""Each email goes out once for each person and event (REQ-7 AC3)."""

import asyncio
import logging
import os
from datetime import timedelta

import psycopg
import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks
from app.db.models import AdminAction, Invite, Notification, User
from app.jobs import Job
from app.notify import postmark as postmark_api
from app.notify import queue, sending
from app.settings import get_settings
from tests.notify.conftest import Postmark
from tests.support.accounts import add_user
from tests.support.servers import port, run, running, status, wait_until
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]


async def ask(db: AsyncSession, user: User, kind: str = "test_required") -> Job:
    """What a feature does: the row, in its own transaction."""
    job = await queue.add(db, kind, 7, user_id=user.id)
    await db.commit()
    return job


async def rows(db: AsyncSession) -> list[Notification]:
    await db.rollback()
    found = select(Notification).order_by(Notification.id)
    return list(await db.scalars(found.execution_options(populate_existing=True)))


async def age_claims(db: AsyncSession, age: timedelta) -> None:
    await db.execute(
        update(Notification).values(claimed_at=func.clock_timestamp() - age)
    )
    await db.commit()


def alerts(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    """The lines that go to Sentry."""
    return [line for line in caplog.records if line.levelno >= logging.ERROR]


async def test_a_committed_row_is_one_message_in_sent_mail(
    db: AsyncSession, sessions: Sessions
) -> None:
    user = await add_user(db, "Priya Raman")
    with running("local"):
        wait_until(lambda: status(f"http://127.0.0.1:{port(2)}/healthz") == 200)
        await run_tasks(sessions, await ask(db, user))
        printed = run("bin/sent-mail", env=dict(os.environ)).stdout
    assert printed.count("Subject: ") == 1
    assert "Subject: Test email 7" in printed
    assert "To: priya.raman@example.com" in printed
    assert "From: Lotline <lotline@example.com>" in printed
    assert f"http://{os.environ['APP_HOST']}/lots/1268" in printed
    (row,) = await rows(db)
    assert row.sent_at is not None


async def test_a_row_rolled_back_sends_nothing(
    db: AsyncSession, sessions: Sessions, postmark: Postmark
) -> None:
    user = await add_user(db, "Priya Raman")
    job = await queue.add(db, "test_required", 7, user_id=user.id)
    await db.rollback()
    await run_tasks(sessions, job, sweep=True)
    assert postmark.messages == []
    assert await rows(db) == []


async def test_the_task_run_twice_sends_once(
    db: AsyncSession, sessions: Sessions, postmark: Postmark
) -> None:
    job = await ask(db, await add_user(db, "Priya Raman"))
    await run_tasks(sessions, job)
    (first,) = await rows(db)
    sent_at = first.sent_at
    await run_tasks(sessions, job, sweep=True)
    assert len(postmark.messages) == 1
    (second,) = await rows(db)
    assert second.sent_at == sent_at


async def test_the_task_run_many_times_at_once_sends_once(
    db: AsyncSession, sessions: Sessions, postmark: Postmark
) -> None:
    job = await ask(db, await add_user(db, "Priya Raman"))

    async def send() -> None:
        async with sessions() as own:
            await sending.send(own, job.ids["notification_id"])

    await asyncio.gather(*(send() for _ in range(5)))
    assert len(postmark.messages) == 1


async def test_the_same_event_asked_for_twice_is_one_row_and_one_message(
    db: AsyncSession, sessions: Sessions, postmark: Postmark
) -> None:
    priya = await add_user(db, "Priya Raman")
    theo = await add_user(db, "Theo Lindqvist")
    jobs = [await ask(db, priya), await ask(db, priya), await ask(db, theo)]
    assert jobs[0] == jobs[1] != jobs[2]
    await run_tasks(sessions, *jobs, sweep=True)
    assert sorted(message["To"] for message in postmark.messages) == [
        "priya.raman@example.com",
        "theo.lindqvist@example.com",
    ]
    assert len(await rows(db)) == 2


@pytest.mark.parametrize(
    ("code", "answer"),
    [
        (422, '{"ErrorCode": 406, "Message": "priya.raman@example.com is inactive"}'),
        (401, '{"ErrorCode": 10, "Message": "Bad or missing API token"}'),
        (503, '{"ErrorCode": 100, "Message": "Maintenance"}'),
        (429, "slow down"),
    ],
)
async def test_a_refused_send_is_tried_again_and_sent_once(
    code: int,
    answer: str,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    caplog: pytest.LogCaptureFixture,
) -> None:
    postmark.answer(code, answer)
    job = await ask(db, await add_user(db, "Priya Raman"))
    done = await run_tasks(sessions, job)
    # Still queued, for later.
    assert ("send_notification", job.ids, "todo") in done
    (row,) = await rows(db)
    assert (row.claimed_at, row.sent_at) == (None, None)
    assert "priya.raman" not in caplog.text

    refused = len(postmark.messages)
    assert refused >= 1
    postmark.accept()
    await run_tasks(sessions, sweep=True)
    await run_tasks(sessions, job, sweep=True)
    assert len(postmark.messages) == refused + 1
    (row,) = await rows(db)
    assert row.sent_at is not None


async def test_postmark_out_of_reach_is_a_refusal(
    db: AsyncSession, sessions: Sessions, monkeypatch: pytest.MonkeyPatch
) -> None:
    job = await ask(db, await add_user(db, "Priya Raman"))
    # Nothing listens on port 1.
    nowhere = get_settings().model_copy(
        update={"local_services_url": "http://127.0.0.1:1"}
    )
    monkeypatch.setattr(sending, "get_settings", lambda: nowhere)
    await run_tasks(sessions, job)
    (row,) = await rows(db)
    assert (row.claimed_at, row.sent_at) == (None, None)


async def test_a_stop_between_claim_and_result_is_one_alert_and_no_resend(
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    job = await ask(db, await add_user(db, "Priya Raman"))

    async def stops(*_args: object, **_kwargs: object) -> None:
        raise asyncio.CancelledError

    with monkeypatch.context() as patched:
        patched.setattr(postmark_api, "deliver", stops)
        with pytest.raises(asyncio.CancelledError):
            async with sessions() as own:
                await sending.send(own, job.ids["notification_id"])

    (row,) = await rows(db)
    assert row.claimed_at is not None
    await age_claims(db, timedelta(minutes=9, seconds=50))
    await run_tasks(sessions, job, sweep=True)
    assert alerts(caplog) == []

    await age_claims(db, timedelta(minutes=10, seconds=1))
    for _ in range(3):
        await run_tasks(sessions, job, sweep=True)
    assert len(alerts(caplog)) == 1
    assert postmark.messages == []
    (row,) = await rows(db)
    assert row.sent_at is None


async def test_an_answer_that_settles_nothing_is_never_resent(
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    caplog: pytest.LogCaptureFixture,
) -> None:
    postmark.answer(500, "")
    job = await ask(db, await add_user(db, "Priya Raman"))
    await run_tasks(sessions, job)
    postmark.accept()
    await run_tasks(sessions, job, sweep=True)
    assert len(postmark.messages) == 1
    assert alerts(caplog) == []
    (row,) = await rows(db)
    assert row.claimed_at is not None
    assert row.sent_at is None


async def test_the_first_sweep_sends_what_a_stopped_worker_missed(
    db: AsyncSession, sessions: Sessions, postmark: Postmark
) -> None:
    await ask(db, await add_user(db, "Priya Raman"))
    await db.execute(
        update(Notification).values(created_at=func.now() - timedelta(hours=5))
    )
    await db.commit()
    await run_tasks(sessions, sweep=True)
    assert len(postmark.messages) == 1
    (row,) = await rows(db)
    assert row.sent_at is not None


async def test_only_an_optional_kind_can_be_turned_off(
    db: AsyncSession, sessions: Sessions, postmark: Postmark
) -> None:
    user = await add_user(db, "Priya Raman")
    optional = await ask(db, user, "test_optional")
    required = await ask(db, user, "test_required")
    # Turned off after the rows were written.
    user.emails_off = ["test_optional", "test_required"]
    await db.commit()
    await run_tasks(sessions, optional, required)
    await run_tasks(sessions, optional, required, sweep=True)
    first, second = await rows(db)
    assert (first.sent_at, first.claimed_at) == (None, None)
    assert first.skipped_at is not None
    assert second.sent_at is not None
    assert len(postmark.messages) == 1


async def test_an_erased_address_is_never_written_to(
    db: AsyncSession, sessions: Sessions, postmark: Postmark
) -> None:
    user = await add_user(db, "Priya Raman")
    await ask(db, user)
    user.email, user.deleted_at = None, func.now()
    await db.commit()
    await run_tasks(sessions, sweep=True)
    assert postmark.messages == []
    (row,) = await rows(db)
    assert row.skipped_at is not None


async def test_an_invited_person_gets_one_message(
    db: AsyncSession, sessions: Sessions, postmark: Postmark
) -> None:
    admin = await add_user(db, "Alex Admin")
    action = AdminAction(admin_id=admin.id, action="invite")
    db.add(action)
    await db.flush()
    invite = Invite(
        email="marcus@example.com",
        admin_action_id=action.id,
        expires_at=func.now() + timedelta(days=7),
    )
    db.add(invite)
    await db.flush()
    jobs = [
        await queue.add(db, "test_required", invite.id, invite_id=invite.id)
        for _ in range(2)
    ]
    await db.commit()
    await run_tasks(sessions, *jobs, sweep=True)
    assert [message["To"] for message in postmark.messages] == ["marcus@example.com"]


async def test_the_api_can_start_the_task(client: AsyncClient) -> None:
    """`client` runs the API's start-up. The job goes on the real queue, which no worker reads."""
    await tasks.start(Job("send_notification", {"notification_id": 987654321}))
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
        removed = connection.execute(
            "DELETE FROM procrastinate_jobs WHERE args = %s::jsonb RETURNING task_name",
            ['{"notification_id": 987654321}'],
        ).fetchall()
    assert removed == [("send_notification",)]
