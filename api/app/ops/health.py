"""Whether the database and the worker are well."""

import logging
from datetime import timedelta

from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import WorkerHeartbeat

BEAT_SECONDS = 10
STALE_AFTER = timedelta(seconds=30)

log = logging.getLogger(__name__)


async def database_answers(db: AsyncSession) -> bool:
    try:
        await db.execute(text("SELECT 1"))
    except DBAPIError:
        log.warning("the database does not answer")
        return False
    return True


async def beat(db: AsyncSession, worker: str) -> None:
    """Records that a worker is running, and ends any report that it had stopped."""
    seen = {"last_seen_at": func.clock_timestamp(), "stale_reported_at": None}
    await db.execute(
        insert(WorkerHeartbeat)
        .values(worker=worker, **seen)
        .on_conflict_do_update(index_elements=["worker"], set_=seen)
    )
    await db.commit()


async def worker_is_alive(db: AsyncSession) -> bool:
    """Whether any worker was seen lately. The first check to find that none was tells Sentry."""
    if not await database_answers(db):
        return False
    stale = WorkerHeartbeat.last_seen_at < func.clock_timestamp() - STALE_AFTER
    newest = (
        select(WorkerHeartbeat.worker, stale.label("stale"))
        .order_by(WorkerHeartbeat.last_seen_at.desc())
        .limit(1)
    )
    row = (await db.execute(newest)).one_or_none()
    if row is None:
        return False
    if not row.stale:
        return True

    # Only one check, of any copy of the API, changes the row, so each outage is one event.
    first = await db.scalar(
        update(WorkerHeartbeat)
        .where(
            WorkerHeartbeat.worker == row.worker,
            WorkerHeartbeat.stale_reported_at.is_(None),
            stale,
        )
        .values(stale_reported_at=func.clock_timestamp())
        .returning(WorkerHeartbeat.worker)
    )
    await db.commit()
    if first:
        log.error("the worker has not been seen for over 30 seconds")
    return False
