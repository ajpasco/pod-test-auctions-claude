"""Signed-in browsers."""

import hashlib
import json
import secrets
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Session, User

LIFETIME = timedelta(days=30)
# Each API copy LISTENs here, so an ended session stops its live pages' standing at once.
CHANNEL = "session_ends"


def hash_token(token: str) -> str:
    """What is stored in place of a token. The token is random, so it needs no salt."""
    return hashlib.sha256(token.encode()).hexdigest()


async def user_for(db: AsyncSession, token: str | None) -> User | None:
    """The user a session's token belongs to, by the database's clock. None when there is no
    session, or it has ended."""
    if not token:
        return None
    user: User | None = await db.scalar(
        select(User)
        .join(Session, Session.user_id == User.id)
        .where(
            Session.token_hash == hash_token(token),
            Session.expires_at > func.clock_timestamp(),
            User.deleted_at.is_(None),
        )
    )
    return user


async def start(db: AsyncSession, user_id: int) -> str:
    """Signs a browser in and returns its token, for the cookie and nowhere else."""
    token = secrets.token_urlsafe(32)
    db.add(
        Session(
            token_hash=hash_token(token),
            user_id=user_id,
            expires_at=func.clock_timestamp() + LIFETIME,
        )
    )
    await db.commit()
    return token


async def end(db: AsyncSession, token: str) -> None:
    """Signs a browser out, so its token is worth nothing from now on."""
    ended = await db.scalars(
        delete(Session)
        .where(Session.token_hash == hash_token(token))
        .returning(Session.user_id)
    )
    for user_id in ended.all():
        await _tell_live_pages(db, user_id)
    await db.commit()


async def end_all(db: AsyncSession, user_id: int) -> None:
    """Signs an account out everywhere, in the caller's own transaction. A sign-in with the old
    password could still add a session, unless the caller has locked the user's row."""
    await db.execute(delete(Session).where(Session.user_id == user_id))
    await _tell_live_pages(db, user_id)


async def _tell_live_pages(db: AsyncSession, user_id: int) -> None:
    """PostgreSQL sends this when the transaction commits, and only then."""
    notice = json.dumps({"user_id": user_id})
    await db.execute(select(func.pg_notify(CHANNEL, notice)))
