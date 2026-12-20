"""The background tasks. Each is declared here, takes row IDs, calls one function in an area
package and gives the same result when run twice."""

import asyncio
import logging
from types import ModuleType

import psycopg
from procrastinate import App, JobContext, PsycopgConnector, RetryStrategy
from procrastinate.exceptions import AlreadyEnqueued, ProcrastinateException
from psycopg_pool import PoolTimeout
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.accounts import due as accounts
from app.jobs import Job
from app.listings import due as listings
from app.listings import photos
from app.log import due as log
from app.log import publishing
from app.notify import due as notify
from app.notify import sending
from app.notify.errors import NotSent
from app.ops import backup, restore_test
from app.ops import due as ops
from app.payments import deadline, settle
from app.payments import due as payments
from app.settings import get_settings


def make_app(database_url: str) -> App:
    return App(connector=PsycopgConnector(conninfo=database_url))


_logger = logging.getLogger(__name__)

app = make_app(get_settings().database_url.get_secret_value())


async def start(job: Job) -> None:
    """Queues a job, unless the same one is already waiting. Call it after the commit that wrote
    the job's row. The sweep calls it for rows whose job was lost."""
    # The API opens the queue the first time it needs it, so it can start with no database. When it is
    # open, this does nothing.
    try:
        await app.open_async()
    except PoolTimeout, asyncio.CancelledError:
        # The pool has closed itself for good, or is still trying to open for a caller that gave up.
        # Letting go of it makes the next job open a new one.
        await app.close_async()
        raise
    same = ":".join([job.task, *map(str, job.ids.values())])
    task = app.configure_task(job.task, allow_unknown=False, queueing_lock=same)
    try:
        await task.defer_async(**job.ids)
    except AlreadyEnqueued:
        pass


async def start_or_leave(job: Job, seconds: float) -> None:
    """Like `start`, but a queue that fails, or takes longer than `seconds`, is only reported to
    Sentry. The job's row is saved, so the next sweep starts the job."""
    try:
        async with asyncio.timeout(seconds):
            await start(job)
    except TimeoutError, psycopg.Error, ProcrastinateException:
        _logger.exception("a job was not queued, and is left to the sweep")


def _sessions(context: JobContext) -> async_sessionmaker[AsyncSession]:
    """The database sessions the worker was started with."""
    sessions: async_sessionmaker[AsyncSession] = context.additional_context["sessions"]
    return sessions


# Waits 5, 25, 125, 625 and 3,125 seconds, about an hour in all. Then the job fails, which tells
# Sentry, and the next sweep starts another. A waiting job keeps the sweep from starting its own.
_TRY_AGAIN = RetryStrategy(
    max_attempts=5, exponential_wait=5, retry_exceptions=[NotSent]
)


@app.task(name="send_notification", pass_context=True, retry=_TRY_AGAIN)
async def send_notification(context: JobContext, notification_id: int) -> None:
    async with _sessions(context)() as db:
        await sending.send(db, notification_id)


@app.task(name="check_photo", pass_context=True)
async def check_photo(context: JobContext, photo_id: int) -> None:
    async with _sessions(context)() as db:
        await photos.check(db, photo_id)


@app.task(name="publish_log", pass_context=True)
async def publish_log(context: JobContext, auction_id: int) -> None:
    async with _sessions(context)() as db:
        await publishing.publish(db, auction_id)


@app.task(name="settle_payment", pass_context=True)
async def settle_payment(context: JobContext, order_id: int) -> None:
    async with _sessions(context)() as db:
        await settle.settle(db, order_id)


@app.task(name="close_unpaid_order", pass_context=True)
async def close_unpaid_order(context: JobContext, order_id: int) -> None:
    async with _sessions(context)() as db:
        await deadline.close(db, order_id)


@app.task(name="back_up", pass_context=True)
async def back_up(context: JobContext) -> None:
    async with _sessions(context)() as db:
        await backup.back_up(db, get_settings())


@app.task(name="test_restore", pass_context=True)
async def test_restore(context: JobContext) -> None:
    async with _sessions(context)() as db:
        await restore_test.run(db)


@app.periodic(cron="* * * * *")
@app.task(name="sweep", queueing_lock="sweep", pass_context=True)
async def sweep(context: JobContext, timestamp: int) -> None:
    """Each minute, starts whatever is due in each area. One area's failure stops no other."""
    sessions = _sessions(context)

    async def look(area: ModuleType) -> None:
        async with sessions() as db:
            jobs = await area.due(db)
        for job in jobs:
            await start(job)

    results = await asyncio.gather(
        *(look(area) for area in (accounts, listings, log, notify, payments, ops)),
        return_exceptions=True,
    )
    if errors := [result for result in results if isinstance(result, Exception)]:
        raise ExceptionGroup("part of the sweep failed", errors)
