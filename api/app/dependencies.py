"""What endpoints depend on: a database session and the access checks."""

from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import timedelta
from typing import Annotated

from fastapi import Cookie, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app import observability
from app.accounts import csrf, rate_limits, sessions
from app.accounts.errors import (
    AccountSuspended,
    AdminCannotBid,
    EmailNotConfirmed,
    NotAdmin,
    NotSignedIn,
    WrongCsrfToken,
    WrongOrigin,
)
from app.db.models import User
from app.refusals import Refusal
from app.settings import get_settings


async def db_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.sessions() as db:
        yield db


DbSession = Annotated[AsyncSession, Depends(db_session)]
SessionToken = Annotated[
    str | None, Cookie(alias="lotline_session", include_in_schema=False)
]


async def viewer(db: DbSession, session_token: SessionToken = None) -> User | None:
    """The signed-in user, or None. For public endpoints that show a signed-in person more. It
    refuses nobody, so it is not an access check."""
    user = await sessions.user_for(db, session_token)
    if user:
        observability.set_user(user.id)
    return user


Viewer = Annotated[User | None, Depends(viewer)]


async def current_user(user: Viewer) -> User:
    """The signed-in user. Raises NotSignedIn when there is none."""
    if user is None:
        raise NotSignedIn
    return user


CurrentUser = Annotated[User, Depends(current_user)]


async def require_confirmed_email(user: CurrentUser) -> User:
    """For anything that bids or sells (REQ-1 AC3)."""
    if user.email_confirmed_at is None:
        raise EmailNotConfirmed
    return user


async def require_not_suspended(user: CurrentUser) -> User:
    """For anything that bids, sells, rates or invites (REQ-11 AC6)."""
    if user.suspended_at is not None:
        raise AccountSuspended
    return user


async def require_not_admin(user: CurrentUser) -> User:
    """For anything that bids: no admin can create, change or delete a bid (REQ-11 AC2)."""
    if user.is_admin:
        raise AdminCannotBid
    return user


async def require_admin(user: CurrentUser) -> User:
    """For every admin endpoint. A suspended admin is refused too, or they could restore
    themselves."""
    if not user.is_admin:
        raise NotAdmin
    return await require_not_suspended(user)


AdminUser = Annotated[User, Depends(require_admin)]


async def csrf_check(
    user: Viewer,
    session_token: SessionToken = None,
    origin: Annotated[str | None, Header(include_in_schema=False)] = None,
    x_csrf_token: Annotated[str | None, Header(include_in_schema=False)] = None,
) -> None:
    """For every endpoint that changes data. The request must come from the app's own address and,
    from a signed-in person, carry the token `GET /api/session` gives their session."""
    if origin != get_settings().app_origin:
        raise WrongOrigin
    if user and session_token and not csrf.matches(session_token, x_csrf_token):
        raise WrongCsrfToken


def limit_by_account(
    name: str, limit: int, window: timedelta, refusal: type[Refusal]
) -> Callable[..., Awaitable[None]]:
    """A check that lets each account make `limit` requests in a window, then raises `refusal`."""

    async def check(db: DbSession, user: CurrentUser) -> None:
        if not await rate_limits.count(db, f"{name}:{user.id}", limit, window):
            raise refusal

    return check
