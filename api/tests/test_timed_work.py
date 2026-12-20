"""The minute sweep and the worker's quarter-second loop."""

import asyncio
import logging
import os
from collections.abc import AsyncIterator

import psycopg
import pytest
from procrastinate.testing import InMemoryConnector
from psycopg_pool import AsyncConnectionPool, PoolTimeout
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks, worker
from app.accounts import due as accounts_due
from app.db.engine import make_engine, make_sessions
from app.jobs import Job
from app.notify import due as notify_due
from app.settings import get_settings
from tests.support.accounts import add_user
from tests.support.rows import every_row
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]


@pytest.fixture
async def sessions() -> AsyncIterator[Sessions]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


async def test_a_sweep_with_nothing_due_changes_nothing(
    sessions: Sessions, db: AsyncSession
) -> None:
    await add_user(db, "Priya Raman")
    before = await every_row(db)
    done = await run_tasks(sessions, sweep=True)
    assert {(task, status) for task, _, status in done} == {("sweep", "succeeded")}
    assert await every_row(db) == before


async def test_one_areas_failure_does_not_stop_the_others(
    sessions: Sessions, monkeypatch: pytest.MonkeyPatch
) -> None:
    looked = []

    async def fails(_db: AsyncSession) -> list[Job]:
        raise RuntimeError("failed on purpose")

    async def looks(_db: AsyncSession) -> list[Job]:
        looked.append("notify")
        return []

    monkeypatch.setattr(accounts_due, "due", fails)
    monkeypatch.setattr(notify_due, "due", looks)
    done = await run_tasks(sessions, sweep=True)
    assert looked
    assert {status for _, _, status in done} == {"failed"}


async def test_a_job_already_waiting_is_not_started_again() -> None:
    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue) as app:
        async with app.open_async():
            for photo_id in (1, 1, 2):
                await tasks.start(Job("check_photo", {"photo_id": photo_id}))
    assert [job["args"] for job in queue.jobs.values()] == [
        {"photo_id": 1},
        {"photo_id": 2},
    ]


async def test_a_failed_opening_does_not_keep_the_queue_shut(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The database refuses every connection at this process's first job, then comes back."""
    job = Job("check_photo", {"photo_id": 987654321})

    async def refuses(*_args: object, **_settings: object) -> None:
        raise psycopg.OperationalError("refused on purpose")

    async def waits_less(pool: AsyncConnectionPool, **_settings: float) -> None:
        await wait(pool, timeout=0.2)

    wait = AsyncConnectionPool.wait
    try:
        with monkeypatch.context() as down:
            down.setattr(psycopg.AsyncConnection, "connect", refuses)
            down.setattr(AsyncConnectionPool, "wait", waits_less)
            with pytest.raises(PoolTimeout):
                await tasks.start(job)
        await tasks.start(job)
    finally:
        await tasks.app.close_async()
        with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
            removed = connection.execute(
                "DELETE FROM procrastinate_jobs WHERE args = %s::jsonb RETURNING task_name",
                ['{"photo_id": 987654321}'],
            ).fetchall()
    assert removed == [("check_photo",)]


async def test_the_loop_with_nothing_due_changes_nothing(
    sessions: Sessions, db: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    await add_user(db, "Priya Raman")
    before = await every_row(db)
    loop = asyncio.create_task(worker.keep_time(sessions))
    await asyncio.sleep(1)
    assert not loop.done()
    loop.cancel()
    assert caplog.records == []
    assert await every_row(db) == before


async def test_a_failing_step_is_reported_once_and_stops_nothing(
    sessions: Sessions, caplog: pytest.LogCaptureFixture
) -> None:
    ran = 0

    async def fails(_sessions: Sessions) -> None:
        raise RuntimeError("failed on purpose")

    async def works(_sessions: Sessions) -> None:
        nonlocal ran
        ran += 1

    loop = asyncio.create_task(worker.keep_time(sessions, (fails, works)))
    await asyncio.sleep(1)
    assert not loop.done()
    loop.cancel()
    assert 3 <= ran <= 5
    # Only a line at the error level goes to Sentry.
    errors = [line for line in caplog.records if line.levelno >= logging.ERROR]
    assert len(errors) == 1
