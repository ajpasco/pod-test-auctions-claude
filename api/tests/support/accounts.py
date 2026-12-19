"""Makes accounts and sessions for tests."""

import hashlib
import secrets
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Session, User


async def add_user(db: AsyncSession, name: str) -> User:
    user = User(
        email=f"{name.lower().replace(' ', '.')}@example.com",
        display_name=name,
        email_confirmed_at=func.now(),
    )
    db.add(user)
    await db.commit()
    return user


async def sign_in(
    db: AsyncSession, user: User, lasts: timedelta = timedelta(days=30)
) -> dict[str, str]:
    """Returns the headers of a signed-in browser."""
    token = secrets.token_urlsafe(32)
    db.add(
        Session(
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            user_id=user.id,
            expires_at=func.now() + lasts,
        )
    )
    await db.commit()
    return {"Cookie": f"lotline_session={token}"}
