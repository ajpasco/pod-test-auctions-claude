"""What is due to be sent. The minute sweep calls `due`."""

import logging
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Notification
from app.jobs import Job
from app.notify import queue

# A claim this old with no result is never going to get one.
STUCK_AFTER = timedelta(minutes=10)

log = logging.getLogger(__name__)

_unfinished = (Notification.sent_at.is_(None), Notification.skipped_at.is_(None))


async def due(db: AsyncSession) -> list[Job]:
    """A send for each notification still waiting. Also writes the ending-soon ones (STR-41)."""
    await _report_stuck(db)
    waiting = await db.scalars(
        select(Notification.id)
        .where(*_unfinished, Notification.claimed_at.is_(None))
        .order_by(Notification.id)
    )
    return [queue.job(notification_id) for notification_id in waiting]


async def _report_stuck(db: AsyncSession) -> None:
    """Tells Sentry, once, of each claim with no result. The email may have gone out, so it is
    never sent again."""
    stuck = await db.scalars(
        update(Notification)
        .where(
            *_unfinished,
            Notification.claimed_at < func.clock_timestamp() - STUCK_AFTER,
            Notification.stuck_reported_at.is_(None),
        )
        .values(stuck_reported_at=func.clock_timestamp())
        .returning(Notification.id)
    )
    found = sorted(stuck)
    await db.commit()
    if found:
        log.error(
            "it is not known if an email was sent, and it will not be resent. Search Postmark for"
            " its notification_id",
            extra={"fields": {"notification_ids": found}},
        )
