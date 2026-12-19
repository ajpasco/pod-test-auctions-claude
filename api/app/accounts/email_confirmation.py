"""Confirming an email address by an emailed link (REQ-1 AC3)."""

from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import rate_limits
from app.accounts.errors import ConfirmationExpired, TooManyConfirmations
from app.accounts.sessions import hash_token
from app.db.models import AccountToken, User
from app.jobs import Job
from app.notify import queue

KIND = "confirm_email"
LIFETIME = timedelta(days=1)
# Anyone with an invite can join with another person's address, so the emails to it are limited.
LIMIT = 5
WINDOW = timedelta(hours=1)


async def add_link(db: AsyncSession, user_id: int) -> Job:
    """Asks for an email with a new link, in the caller's own transaction. Start the job after the
    commit. Earlier links still work, as their emails may arrive later."""
    link = AccountToken(kind=KIND, user_id=user_id, expires_at=func.now() + LIFETIME)
    db.add(link)
    await db.flush()
    return await queue.add(db, KIND, link.id, user_id=user_id)


async def send_again(db: AsyncSession, user_id: int) -> Job:
    """Emails a new link. Raises TooManyConfirmations over the limit."""
    if not await rate_limits.count(db, f"{KIND}:{user_id}", LIMIT, WINDOW):
        raise TooManyConfirmations
    job = await add_link(db, user_id)
    await db.commit()
    return job


async def send_again_for(db: AsyncSession, token: str) -> Job | None:
    """Emails a new link to the account a link was for, whether it was used or is too old. None
    when there is no such account or it is over the limit, which the caller must not tell."""
    user_id = await db.scalar(
        select(AccountToken.user_id)
        .join(User, User.id == AccountToken.user_id)
        .where(
            AccountToken.kind == KIND,
            AccountToken.token_hash == hash_token(token),
            User.deleted_at.is_(None),
        )
    )
    if user_id is None:
        return None
    try:
        return await send_again(db, user_id)
    except TooManyConfirmations:
        return None


async def confirm(db: AsyncSession, token: str) -> None:
    """Uses a link. Raises ConfirmationExpired unless it can still be used."""
    # Of two requests with one link, the second waits here, then finds it used.
    user_id = await db.scalar(
        update(AccountToken)
        .where(
            AccountToken.kind == KIND,
            AccountToken.token_hash == hash_token(token),
            AccountToken.used_at.is_(None),
            AccountToken.expires_at > func.clock_timestamp(),
            AccountToken.user_id.in_(select(User.id).where(User.deleted_at.is_(None))),
        )
        .values(used_at=func.clock_timestamp())
        .returning(AccountToken.user_id)
    )
    if user_id is None:
        raise ConfirmationExpired
    await db.execute(
        update(User)
        .where(User.id == user_id, User.email_confirmed_at.is_(None))
        .values(email_confirmed_at=func.clock_timestamp())
    )
    await db.commit()
