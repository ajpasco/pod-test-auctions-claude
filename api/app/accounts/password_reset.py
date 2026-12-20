"""Resetting a forgotten password by an emailed link (REQ-1 AC4, AC5, AC7)."""

from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import passwords, rate_limits, sessions, sign_in
from app.accounts.errors import ResetExpired
from app.db.models import AccountToken, User
from app.jobs import Job
from app.notify import queue

KIND = "reset_password"
LIFETIME = timedelta(hours=1)
# Anyone can ask with another person's address, so the emails to it are limited.
LIMIT = 5
WINDOW = timedelta(hours=1)


async def ask(db: AsyncSession, email: str) -> Job | None:
    """Asks for an email with a link. Start the job it returns. None when the email has no account
    or is over the limit, which the caller must not tell. Earlier links still work, as their
    emails may arrive later."""
    user_id = await db.scalar(
        select(User.id).where(
            func.lower(User.email) == email.lower(), User.deleted_at.is_(None)
        )
    )
    if user_id is None:
        # This gives the connection back, as the caller waits before it answers.
        await db.commit()
        return None
    if not await rate_limits.count(db, f"{KIND}:{user_id}", LIMIT, WINDOW):
        return None
    link = AccountToken(kind=KIND, user_id=user_id, expires_at=func.now() + LIFETIME)
    db.add(link)
    await db.flush()
    job = await queue.add(db, "password_reset", link.id, user_id=user_id)
    await db.commit()
    return job


async def check(db: AsyncSession, token: str) -> int:
    """The ID of the account a link is for. Raises ResetExpired unless it can still be used."""
    user_id = await db.scalar(
        select(AccountToken.user_id)
        .join(User, User.id == AccountToken.user_id)
        .where(
            AccountToken.kind == KIND,
            AccountToken.token_hash == sessions.hash_token(token),
            AccountToken.used_at.is_(None),
            AccountToken.expires_at > func.clock_timestamp(),
            User.deleted_at.is_(None),
        )
    )
    if user_id is None:
        raise ResetExpired
    return user_id


async def complete(db: AsyncSession, token: str, password: str) -> None:
    """Uses a link to save a new password. That signs the account out everywhere and ends any
    sign-in pause. Raises ResetExpired unless the link can still be used."""
    user_id = await check(db, token)
    # This gives the connection back while the password is hashed.
    await db.commit()
    password_hash = await passwords.make_hash(password)

    # Of two resets of one account, the second waits here, then finds its link used. A sign-in
    # with the old password waits here too, or has already added the session deleted below.
    user = await db.get_one(User, user_id, with_for_update=True)
    await check(db, token)
    user.password_hash = password_hash
    # The account's other links too: someone else may hold one.
    await db.execute(
        update(AccountToken)
        .where(
            AccountToken.kind == KIND,
            AccountToken.user_id == user_id,
            AccountToken.used_at.is_(None),
        )
        .values(used_at=func.clock_timestamp())
    )
    await sessions.end_all(db, user_id)
    await sign_in.end_pause(db, user.email or "")
    await db.commit()
