"""Confirming an email address by an emailed link."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, current_user
from app.ops.errors import NotAvailable
from app.schemas.email_confirmations import ConfirmationTokenIn

public = APIRouter(prefix="/api/email-confirmations", tags=["email confirmations"])
router = APIRouter(
    prefix="/api/email-confirmations",
    tags=["email confirmations"],
    dependencies=[Depends(current_user)],
)


@router.post("", status_code=204, dependencies=[Depends(csrf_check)])
async def send_email_confirmation() -> None:
    """Emails the signed-in person a new link."""
    raise NotAvailable


@public.post("/complete", status_code=204, dependencies=[Depends(csrf_check)])
async def confirm_email(link: ConfirmationTokenIn) -> None:
    """Confirms the address a link was sent to."""
    raise NotAvailable


@public.post("/resend", status_code=204, dependencies=[Depends(csrf_check)])
async def resend_email_confirmation(link: ConfirmationTokenIn) -> None:
    """Emails a new link to the account an old link was for. The answer is the same for a made-up one."""
    raise NotAvailable
