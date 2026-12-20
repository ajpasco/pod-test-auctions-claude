"""Sample admin actions. They are the sample admin's, so `bin/sample-admin` comes first."""

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AdminAction, Invite, User
from app.seed.accounts import ADMIN

# Marks the sample log as loaded.
REASON = "Listed items of unknown origin twice."


async def load(db: AsyncSession) -> None:
    """Adds an invite in each state, and entries about an account now deleted."""
    admin_id = await _account(db, ADMIN[0])
    if admin_id is None or await db.scalar(
        select(AdminAction.id).where(AdminAction.reason == REASON)
    ):
        return

    deleted = User(deleted_at=func.now())
    db.add(deleted)
    await db.flush()

    await _invite(db, admin_id, days_ago=17)
    joined = await _invite(db, admin_id, days_ago=12)
    joined.used_at = func.now() - timedelta(days=11)
    joined.new_user_id = await _account(db, "priya@example.com")
    for action, days_ago, reason in (
        ("suspend", 10, REASON),
        ("restore", 9, "Sent proof of purchase."),
    ):
        db.add(
            AdminAction(
                admin_id=admin_id,
                action=action,
                user_id=deleted.id,
                reason=reason,
                created_at=func.now() - timedelta(days=days_ago),
            )
        )
    waiting = await _invite(db, admin_id, days_ago=2)
    waiting.email = "marcus.oyelaran@example.com"
    await db.flush()


async def _account(db: AsyncSession, email: str) -> int | None:
    return await db.scalar(select(User.id).where(func.lower(User.email) == email))


async def _invite(db: AsyncSession, admin_id: int, days_ago: int) -> Invite:
    """An invite with its entry. Nothing is emailed."""
    sent_at = func.now() - timedelta(days=days_ago)
    line = AdminAction(admin_id=admin_id, action="invite", created_at=sent_at)
    db.add(line)
    await db.flush()
    made = Invite(
        admin_action_id=line.id,
        created_at=sent_at,
        expires_at=sent_at + timedelta(days=7),
    )
    db.add(made)
    return made
