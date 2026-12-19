"""How a feature asks for an email."""

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Notification
from app.jobs import Job


async def add(
    db: AsyncSession,
    kind: str,
    subject_id: int,
    *,
    user_id: int | None = None,
    invite_id: int | None = None,
) -> Job:
    """Asks for one email to a user or an invited person, in the caller's own transaction. Give
    `tasks.start` the job after the commit. Without that, the next sweep starts it. Asking again
    for the same person, kind and subject changes nothing."""
    recipient = {"user_id": user_id, "invite_id": invite_id}
    added = await db.scalar(
        insert(Notification)
        .values(kind=kind, subject_id=subject_id, **recipient)
        .on_conflict_do_nothing()
        .returning(Notification.id)
    )
    if added is None:
        added = (
            await db.scalars(
                select(Notification.id).filter_by(
                    kind=kind, subject_id=subject_id, **recipient
                )
            )
        ).one()
    return job(added)


def job(notification_id: int) -> Job:
    return Job("send_notification", {"notification_id": notification_id})
