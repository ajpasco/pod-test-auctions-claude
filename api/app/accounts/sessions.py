"""Signed-in browsers."""

import hashlib

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.errors import NotSignedIn
from app.db.models import Session, User


def hash_token(token: str) -> str:
    """What is stored in place of a token. The token is random, so it needs no salt."""
    return hashlib.sha256(token.encode()).hexdigest()


async def user_for(db: AsyncSession, token: str | None) -> User:
    """The user a session's token belongs to, by the database's clock."""
    user = None
    if token:
        user = await db.scalar(
            select(User)
            .join(Session, Session.user_id == User.id)
            .where(
                Session.token_hash == hash_token(token),
                Session.expires_at > func.clock_timestamp(),
                User.deleted_at.is_(None),
            )
        )
    if user is None:
        raise NotSignedIn
    return user
