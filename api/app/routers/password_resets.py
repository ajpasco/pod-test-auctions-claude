"""Choosing a new password by an emailed link."""

from fastapi import APIRouter, Depends

from app import tasks
from app.accounts import password_reset
from app.dependencies import DbSession, csrf_check
from app.schemas.password_resets import (
    NewPasswordWithTokenIn,
    PasswordResetIn,
    PasswordResetOut,
    ResetTokenIn,
)

public = APIRouter(prefix="/api/password-resets", tags=["password resets"])


@public.post("", dependencies=[Depends(csrf_check)])
async def ask_for_password_reset(
    form: PasswordResetIn, db: DbSession
) -> PasswordResetOut:
    """Emails a link if the address has an account. The answer never says whether it has."""
    if job := await password_reset.ask(db, form.email):
        await tasks.start(job)
    return PasswordResetOut(
        message="If that email has an account, a reset link is on its way."
    )


@public.post("/check", status_code=204, dependencies=[Depends(csrf_check)])
async def check_password_reset(link: ResetTokenIn, db: DbSession) -> None:
    """Refuses a reset link that has been used or has expired."""
    await password_reset.check(db, link.token)


@public.post("/complete", status_code=204, dependencies=[Depends(csrf_check)])
async def complete_password_reset(form: NewPasswordWithTokenIn, db: DbSession) -> None:
    """Saves the new password and ends every session of the account."""
    await password_reset.complete(db, form.token, form.password)
