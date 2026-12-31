"""Confirming an email address by an emailed link."""

from fastapi import APIRouter, Depends

from app import tasks
from app.accounts import email_confirmation
from app.dependencies import CurrentUser, DbSession, csrf_check, current_user
from app.schemas.email_confirmations import ConfirmationTokenIn, EmailConfirmationOut

public = APIRouter(prefix="/api/email-confirmations", tags=["email confirmations"])
router = APIRouter(
    prefix="/api/email-confirmations",
    tags=["email confirmations"],
    dependencies=[Depends(current_user)],
)

# Seconds to wait for the queue before leaving an email to the sweep. The link is saved by then,
# so the answer is the usual one whether the queue takes the email or not (BUG-31).
QUEUE_SECONDS = 1


@router.get("")
async def read_email_confirmation(user: CurrentUser) -> EmailConfirmationOut:
    """The address the signed-in person's links go to."""
    return EmailConfirmationOut(email=user.email or "")


@router.post("", status_code=204, dependencies=[Depends(csrf_check)])
async def send_email_confirmation(db: DbSession, user: CurrentUser) -> None:
    """Emails the signed-in person a new link."""
    job = await email_confirmation.send_again(db, user.id)
    await tasks.start_or_leave(job, QUEUE_SECONDS, wanted=True, wait=0)


@public.post("/complete", status_code=204, dependencies=[Depends(csrf_check)])
async def confirm_email(link: ConfirmationTokenIn, db: DbSession) -> None:
    """Confirms the address a link was sent to."""
    await email_confirmation.confirm(db, link.token)


@public.post("/resend", status_code=204, dependencies=[Depends(csrf_check)])
async def resend_email_confirmation(link: ConfirmationTokenIn, db: DbSession) -> None:
    """Emails a new link to the account an old link was for. The answer is the same for a made-up one."""
    if job := await email_confirmation.send_again_for(db, link.token):
        await tasks.start_or_leave(job, QUEUE_SECONDS, wanted=True, wait=0)
