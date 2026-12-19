"""What endpoints depend on: a database session and the access checks."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Cookie, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app import observability
from app.accounts import sessions
from app.db.models import User


async def db_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.sessions() as db:
        yield db


DbSession = Annotated[AsyncSession, Depends(db_session)]


async def current_user(
    db: DbSession,
    lotline_session: Annotated[str | None, Cookie(include_in_schema=False)] = None,
) -> User:
    """The signed-in user. Raises NotSignedIn when there is none."""
    user = await sessions.user_for(db, lotline_session)
    observability.set_user(user.id)
    return user


CurrentUser = Annotated[User, Depends(current_user)]
