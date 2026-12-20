"""Signing in and out."""

from fastapi import APIRouter, Depends, Response

from app.accounts import sessions
from app.accounts import sign_in as signing_in
from app.dependencies import DbSession, SessionToken, csrf_check, current_user
from app.schemas.auth import SignInIn

public = APIRouter(prefix="/api/auth", tags=["auth"])
router = APIRouter(
    prefix="/api/auth", tags=["auth"], dependencies=[Depends(current_user)]
)


# `SessionToken` in app/dependencies.py reads it.
COOKIE = "lotline_session"


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(sessions.LIFETIME.total_seconds()),
        httponly=True,
        secure=True,
        samesite="lax",
    )


@public.post("/sign-in", status_code=204, dependencies=[Depends(csrf_check)])
async def sign_in(credentials: SignInIn, db: DbSession, response: Response) -> None:
    """Starts a session, in a cookie."""
    token = await signing_in.sign_in(db, credentials.email, credentials.password)
    set_session_cookie(response, token)


@router.post("/sign-out", status_code=204, dependencies=[Depends(csrf_check)])
async def sign_out(
    db: DbSession, response: Response, session_token: SessionToken = None
) -> None:
    """Ends this session on the server."""
    await sessions.end(db, session_token or "")
    response.delete_cookie(COOKIE, httponly=True, secure=True, samesite="lax")
