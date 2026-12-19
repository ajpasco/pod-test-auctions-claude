"""Choosing a new password by an emailed link."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check
from app.ops.errors import NotAvailable
from app.schemas.password_resets import (
    NewPasswordWithTokenIn,
    PasswordResetIn,
    PasswordResetOut,
)

public = APIRouter(prefix="/api/password-resets", tags=["password resets"])


@public.post("", dependencies=[Depends(csrf_check)])
async def ask_for_password_reset(form: PasswordResetIn) -> PasswordResetOut:
    """Emails a link if the address has an account. The answer never says whether it has."""
    raise NotAvailable


@public.post("/complete", status_code=204, dependencies=[Depends(csrf_check)])
async def complete_password_reset(form: NewPasswordWithTokenIn) -> None:
    """Saves the new password and ends every session of the account."""
    raise NotAvailable
