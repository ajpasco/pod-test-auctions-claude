"""Joining by invite."""

from fastapi import APIRouter, Depends, Response

from app import tasks
from app.accounts import sign_up as signing_up
from app.dependencies import DbSession, csrf_check
from app.routers.auth import set_session_cookie
from app.schemas.sign_up import InviteTokenIn, SignUpIn

public = APIRouter(prefix="/api/sign-up", tags=["sign up"])


@public.post("/check", status_code=204, dependencies=[Depends(csrf_check)])
async def check_invite(invite: InviteTokenIn, db: DbSession) -> None:
    """Refuses an invite link that has been used or has expired."""
    await signing_up.check_invite(db, invite.token)


@public.post("", status_code=204, dependencies=[Depends(csrf_check)])
async def sign_up(form: SignUpIn, db: DbSession, response: Response) -> None:
    """Uses an invite to make an account, and signs the person in."""
    token, job = await signing_up.sign_up(
        db, form.token, form.display_name, form.email, form.password
    )
    await tasks.start(job)
    set_session_cookie(response, token)
