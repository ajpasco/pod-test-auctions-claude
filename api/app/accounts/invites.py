"""Inviting a person by email (REQ-1 AC1, REQ-11 AC3 and AC7, REQ-16 AC2)."""

from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.errors import HasAccount, TooManyInvites
from app.admin import actions
from app.db.models import AdminAction, Invite, User
from app.jobs import Job
from app.notify import queue

LIFETIME = timedelta(days=7)
# Each admin can send this many within any DAY.
LIMIT = 20
DAY = timedelta(days=1)


async def invite(db: AsyncSession, admin_id: int, email: str) -> tuple[Invite, Job]:
    """Invites a person. Returns the invite and the job that emails it. An earlier invite to the
    same address that is still open stops working."""
    if await db.scalar(
        select(User.id).where(func.lower(User.email) == func.lower(email))
    ):
        raise HasAccount
    # One at a time for each admin, so invites sent at the same moment cannot pass the limit.
    await db.execute(
        select(User.id).where(User.id == admin_id).with_for_update(key_share=True)
    )
    # It counts the invites themselves, so a refused one uses none up.
    sent = await db.scalar(
        select(func.count())
        .select_from(Invite)
        .join(AdminAction, AdminAction.id == Invite.admin_action_id)
        .where(
            AdminAction.admin_id == admin_id,
            Invite.created_at > func.clock_timestamp() - DAY,
        )
    )
    if sent is not None and sent >= LIMIT:
        raise TooManyInvites
    # One at a time for each address, whichever admin sends it.
    await db.execute(
        select(func.pg_advisory_xact_lock(func.hashtext(func.lower(email))))
    )
    # Sent again, as after an answer that was lost, it replaces the earlier invite, whose link then
    # stops working. So one address's links make at most one account (BUG-31).
    await db.execute(
        update(Invite)
        .where(
            func.lower(Invite.email) == func.lower(email),
            Invite.used_at.is_(None),
            Invite.expires_at > func.clock_timestamp(),
        )
        .values(expires_at=func.clock_timestamp())
    )
    made = Invite(
        email=email,
        admin_action_id=await actions.record(db, admin_id, "invite"),
        expires_at=func.now() + LIFETIME,
    )
    db.add(made)
    await db.flush()
    job = await queue.add(db, "invite", made.id, invite_id=made.id)
    await db.refresh(made)
    await db.commit()
    return made, job


async def erase_expired(db: AsyncSession) -> None:
    """Forgets whom each expired invite was for, and the token its link carried."""
    await db.execute(
        update(Invite)
        .where(Invite.email.is_not(None), Invite.expires_at <= func.clock_timestamp())
        .values(email=None, token_hash=None)
    )
    await db.commit()
