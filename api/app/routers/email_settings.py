"""Which optional emails the signed-in person gets."""

from fastapi import APIRouter, Depends

from app.accounts import email_settings
from app.dependencies import CurrentUser, DbSession, csrf_check, current_user
from app.schemas.email_settings import EmailSettingsIn, EmailSettingsOut

router = APIRouter(
    prefix="/api/email-settings",
    tags=["email settings"],
    dependencies=[Depends(current_user)],
)


@router.get("")
async def read_email_settings(user: CurrentUser) -> EmailSettingsOut:
    return EmailSettingsOut.model_validate(email_settings.chosen(user))


@router.put("", dependencies=[Depends(csrf_check)])
async def save_email_settings(
    settings: EmailSettingsIn, db: DbSession, user: CurrentUser
) -> EmailSettingsOut:
    await email_settings.save(db, user, settings.model_dump())
    return EmailSettingsOut.model_validate(email_settings.chosen(user))
