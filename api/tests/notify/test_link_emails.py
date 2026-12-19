"""A link's token is made by the send task. Only its hash is kept (REQ-1, REQ-16 AC9)."""

import asyncio
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import AccountToken, Notification, User
from app.jobs import Job
from app.notify import queue
from tests.notify.conftest import Postmark
from tests.support.accounts import add_user
from tests.support.rows import every_row
from tests.support.servers import API, Recorder
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

TOKEN = "lt-9c41f7-made-up-for-this-test"


async def ask_for_link(db: AsyncSession, user: User, kind: str = "test_link") -> Job:
    row = AccountToken(
        kind="reset_password",
        user_id=user.id,
        expires_at=func.now() + timedelta(hours=1),
    )
    db.add(row)
    await db.flush()
    job = await queue.add(db, kind, row.id, user_id=user.id)
    await db.commit()
    return job


def token_in(message: dict[str, str]) -> str:
    """The same token in both forms of the message."""
    tokens = {
        found
        for part in ("TextBody", "HtmlBody")
        for found in re.findall(r"token=([\w-]+)", message[part])
    }
    assert len(tokens) == 1
    return tokens.pop()


async def test_only_the_hash_is_stored(
    db: AsyncSession, sessions: async_sessionmaker[AsyncSession], postmark: Postmark
) -> None:
    await run_tasks(sessions, await ask_for_link(db, await add_user(db, "Priya Raman")))
    (message,) = postmark.messages
    token = token_in(message)
    assert len(token) >= 43
    # Postmark would otherwise put its own address in place of the link.
    assert message["TrackLinks"] == "None"
    stored = await every_row(db)
    assert token not in str(stored)
    assert (await db.scalars(select(AccountToken.token_hash))).all() == [
        hashlib.sha256(token.encode()).hexdigest()
    ]


async def test_a_retry_after_a_refusal_sends_a_link_that_works(
    db: AsyncSession, sessions: async_sessionmaker[AsyncSession], postmark: Postmark
) -> None:
    postmark.answer(422, '{"ErrorCode": 300}')
    job = await ask_for_link(db, await add_user(db, "Priya Raman"))
    await run_tasks(sessions, job)
    postmark.accept()
    await run_tasks(sessions, job)
    token = token_in(postmark.messages[-1])
    assert (await db.scalars(select(AccountToken.token_hash))).all() == [
        hashlib.sha256(token.encode()).hexdigest()
    ]


async def test_the_token_is_in_no_log_task_or_sentry_event(
    db: AsyncSession, recorder: Recorder
) -> None:
    user = await add_user(db, "Priya Raman")
    sent = await ask_for_link(db, user)
    fails = await ask_for_link(db, user, "test_link_then_error")
    ids = [job.ids["notification_id"] for job in (sent, fails)]
    done = await asyncio.to_thread(
        subprocess.run,
        [sys.executable, "-m", "tests.notify.link_process", TOKEN, *map(str, ids)],
        cwd=API,
        env={
            **os.environ,
            "SENTRY_DSN_API": recorder.sentry_dsn,
            "LOCAL_SERVICES_URL": f"http://{recorder.address}",
        },
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    (message,) = [
        json.loads(body) for _, path, body in recorder.requests if path == Postmark.PATH
    ]
    assert token_in(message) == TOKEN

    written = done.stdout + done.stderr
    assert "failed on purpose" in written
    assert recorder.sentry_events()
    reported = b"".join(
        body for _, path, body in recorder.requests if path != Postmark.PATH
    ).decode()
    for private in (TOKEN, "priya.raman@example.com", "Priya Raman"):
        assert private not in written
        assert private not in reported

    jobs = json.loads(done.stdout.splitlines()[-1])["jobs"]
    assert {
        json.dumps(args) for task, args, _ in jobs if task == "send_notification"
    } == {json.dumps({"notification_id": i}) for i in ids}
    unsent = await db.get(Notification, ids[1])
    assert unsent is not None
    assert (unsent.claimed_at, unsent.sent_at) == (None, None)
