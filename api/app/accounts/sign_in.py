"""Signing in with an email and password (REQ-1 AC5, AC6)."""

import hashlib
from datetime import datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import passwords, sessions
from app.accounts.errors import SignInPaused, WrongCredentials
from app.db.models import RateLimit, User

# This many wrong passwords within PAUSE stop sign-in for that email, for as long again.
TRIES = 5
PAUSE = timedelta(minutes=15)


async def sign_in(db: AsyncSession, email: str, password: str) -> str:
    """Starts a session and returns its token. An email with no account is treated the same as a
    wrong password, at every step."""
    # PostgreSQL text cannot hold a zero byte.
    email = email.lower().replace("\0", "")
    this_try = await _count_try(db, email)
    user = await db.scalar(select(User).where(func.lower(User.email) == email))
    # This also gives the connection back while the password is checked.
    await db.commit()
    right = await passwords.matches(password, user.password_hash if user else None)
    if not user or not right or user.deleted_at:
        raise WrongCredentials
    # A reset may have replaced the password since it was read. Until this commits, the lock makes
    # a reset wait, so the reset then ends this session too.
    unchanged = select(User.id).where(
        User.id == user.id, User.password_hash == user.password_hash
    )
    if await db.scalar(unchanged.with_for_update(read=True)) is None:
        raise WrongCredentials
    await db.execute(delete(RateLimit).where(RateLimit.key == this_try))
    return await sessions.start(db, user.id)


async def count_try(db: AsyncSession, email: str) -> str:
    """Counts a password typed for this email somewhere else, such as to delete the account, as a
    sign-in try. Raises SignInPaused, and returns the key to pass to `forget_try` if it is right.
    The caller commits."""
    return await _count_try(db, email.lower().replace("\0", ""))


async def forget_try(db: AsyncSession, key: str) -> None:
    """Uncounts a try whose password was right, in the caller's own transaction."""
    await db.execute(delete(RateLimit).where(RateLimit.key == key))


async def end_pause(db: AsyncSession, email: str) -> None:
    """Forgets an email's wrong passwords, in the caller's own transaction."""
    keys = _try_keys(_hash_email(email.lower()))
    await db.execute(delete(RateLimit).where(RateLimit.key.in_(keys)))


def _hash_email(email: str) -> str:
    return hashlib.sha256(email.encode()).hexdigest()


def _try_keys(email_hash: str) -> list[str]:
    return [f"sign-in:{email_hash}:{number}" for number in range(TRIES)]


async def _count_try(db: AsyncSession, email: str) -> str:
    """Counts a try as a wrong one and returns its key, to delete if the password is right.
    Counting first means that tries sent at the same moment cannot get round the pause.

    `rate_limits.count` keeps one window, so it would let five tries pass around a window's end.
    This keeps the times of the last five instead. Sign-in is paused while the newest is under 15
    minutes old, if all five came within 15 minutes.
    """
    email_hash = _hash_email(email)
    keys = _try_keys(email_hash)
    # One at a time for each email, until the caller commits.
    await db.execute(select(func.pg_advisory_xact_lock(func.hashtext(email_hash))))
    now: datetime = (await db.execute(select(func.clock_timestamp()))).scalar_one()
    found = await db.execute(
        select(RateLimit.key, RateLimit.window_started_at).where(
            RateLimit.key.in_(keys)
        )
    )
    tried = {key: at for key, at in found}
    if len(tried) == TRIES:
        oldest, newest = min(tried.values()), max(tried.values())
        if newest - oldest < PAUSE and now - newest < PAUSE:
            raise SignInPaused
    # An unused key, or the one of the oldest try.
    key = min(keys, key=lambda key: (key in tried, tried.get(key, now)))
    await db.execute(
        insert(RateLimit)
        .values(key=key, window_started_at=now, count=1)
        .on_conflict_do_update(index_elements=["key"], set_={"window_started_at": now})
    )
    return key
