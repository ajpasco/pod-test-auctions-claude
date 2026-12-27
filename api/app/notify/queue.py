"""How a feature asks for an email."""

import json

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Notification
from app.jobs import Job

# Each new row of a user's is told here at its commit, so their pages load the bell's list again
# (REQ-23 AC9). The message carries the user's ID and nothing else.
CHANNEL = "user_notices"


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
    if added is not None and user_id is not None:
        await tell(db, user_id)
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


async def tell(db: AsyncSession, user_id: int) -> None:
    """PostgreSQL sends it when the transaction commits, and never if it does not."""
    notice = json.dumps({"user_id": user_id})
    await db.execute(select(func.pg_notify(CHANNEL, notice)))
