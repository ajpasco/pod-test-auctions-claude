"""Joining by invite."""

from fastapi import APIRouter, Depends, Request, Response
from pydantic import ValidationError

from app import tasks
from app.accounts import sign_up as signing_up
from app.dependencies import DbSession, csrf_check
from app.routers.auth import set_session_cookie
from app.schemas.sign_up import InviteTokenIn, SignUpIn

public = APIRouter(prefix="/api/sign-up", tags=["sign up"])

# Seconds to wait for the queue before leaving an email to the sweep.
QUEUE_SECONDS = 1


@public.post("/check", status_code=204, dependencies=[Depends(csrf_check)])
async def check_invite(invite: InviteTokenIn, db: DbSession) -> None:
    """Refuses an invite link that has been used or has expired."""
    await signing_up.check_invite(db, invite.token)


async def every_message(request: Request, db: DbSession) -> None:
    """A wrong field stops the form before `sign_up` can say a name or email is taken. With a link
    that works, this says them all at once (REQ-1 AC2, BUG-34)."""
    try:
        body = await request.json()
    except ValueError:
        return
    if not isinstance(body, dict):
        return
    try:
        SignUpIn.model_validate(body)
    except ValidationError as error:
        # The same names and messages as the app's answer to a refused model.
        wrong: dict[str, str] = {}
        for problem in error.errors():
            name = ".".join(str(part) for part in problem["loc"]) or "request"
            wrong.setdefault(name, problem["msg"])
        await signing_up.refuse_beside(
            db, body.get("token"), body.get("display_name"), body.get("email"), wrong
        )


@public.post(
    "",
    status_code=204,
    dependencies=[Depends(csrf_check), Depends(every_message)],
)
async def sign_up(form: SignUpIn, db: DbSession, response: Response) -> None:
    """Uses an invite to make an account, and signs the person in."""
    token, job = await signing_up.sign_up(
        db, form.token, form.display_name, form.email, form.password
    )
    # The account is saved, so the person is signed in. An email the queue does not take now is
    # left to the sweep (BUG-31).
    await tasks.start_or_leave(job, QUEUE_SECONDS, wanted=True, wait=0)
    set_session_cookie(response, token)
