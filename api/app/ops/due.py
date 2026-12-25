"""What is due for the running of the app. The minute sweep calls `due`."""

import logging
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import OpsRun
from app.jobs import Job
from app.ops import backup, restore_test

# The team is told when nothing has passed for this long (REQ-16 AC7).
OVERDUE = {"backup": timedelta(hours=26), "restore_test": timedelta(days=35)}
_ALERTS = {
    "backup": "no backup has passed for over 26 hours",
    "restore_test": "no restore test has passed for over 35 days",
}

log = logging.getLogger(__name__)


async def due(db: AsyncSession) -> list[Job]:
    """A backup once the newest is 24 hours old, and a restore test once the last passed is 30
    days old. Alerts the team, once, when either is overdue."""
    for kind, after in OVERDUE.items():
        if await _first_to_see_overdue(db, kind, after):
            log.error(_ALERTS[kind])
    jobs = []
    if await backup.is_due(db):
        jobs.append(Job("back_up"))
    if await restore_test.is_due(db):
        jobs.append(Job("test_restore"))
    return jobs


async def _first_to_see_overdue(db: AsyncSession, kind: str, after: timedelta) -> bool:
    """Marks the newest run that passed, or the first run if none passed, once it is `after` old.
    Only the one sweep that marks it alerts, so each overdue spell is one alert."""
    runs = select(OpsRun.id).where(OpsRun.kind == kind)
    newest_passed = runs.where(OpsRun.result == "passed").order_by(
        OpsRun.started_at.desc(), OpsRun.id.desc()
    )
    first = runs.order_by(OpsRun.started_at, OpsRun.id)
    marked_run = await db.scalar(newest_passed.limit(1)) or await db.scalar(
        first.limit(1)
    )
    if marked_run is None:
        return False
    marked = await db.scalar(
        update(OpsRun)
        .where(
            OpsRun.id == marked_run,
            OpsRun.overdue_reported_at.is_(None),
            OpsRun.started_at < func.now() - after,
        )
        .values(overdue_reported_at=func.clock_timestamp())
        .returning(OpsRun.id)
    )
    await db.commit()
    return marked is not None
