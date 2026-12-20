"""Choosing a new password by an emailed link."""

import asyncio
import time
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends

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

# Every answer to a request for a link takes at least this long. An email with an account needs more
# work than one without, so this must stay well above what that work takes.
ANSWER_SECONDS = 0.5


async def arrived_at() -> float:
    return time.monotonic()


# `arrived_at` comes first, so the time counts from before the other checks.
@public.post("", dependencies=[Depends(arrived_at), Depends(csrf_check)])
async def ask_for_password_reset(
    form: PasswordResetIn,
    db: DbSession,
    after_answer: BackgroundTasks,
    arrived: Annotated[float, Depends(arrived_at)],
) -> PasswordResetOut:
    """Emails a link if the address has an account. The answer never says whether it has."""
    try:
        if job := await password_reset.ask(db, form.email):
            # The queue can be slow to open, and only an email with an account needs it.
            after_answer.add_task(tasks.start_or_leave, job)
    finally:
        await asyncio.sleep(arrived + ANSWER_SECONDS - time.monotonic())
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
