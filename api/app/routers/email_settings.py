"""Which optional emails the signed-in person gets."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, current_user
from app.ops.errors import NotAvailable
from app.schemas.email_settings import EmailSettingsIn, EmailSettingsOut

router = APIRouter(
    prefix="/api/email-settings",
    tags=["email settings"],
    dependencies=[Depends(current_user)],
)


@router.get("")
async def read_email_settings() -> EmailSettingsOut:
    raise NotAvailable


@router.put("", dependencies=[Depends(csrf_check)])
async def save_email_settings(settings: EmailSettingsIn) -> EmailSettingsOut:
    raise NotAvailable
