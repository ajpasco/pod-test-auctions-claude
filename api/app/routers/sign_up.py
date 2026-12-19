"""Joining by invite."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check
from app.ops.errors import NotAvailable
from app.schemas.sign_up import InviteTokenIn, SignUpIn

public = APIRouter(prefix="/api/sign-up", tags=["sign up"])


@public.post("/check", status_code=204, dependencies=[Depends(csrf_check)])
async def check_invite(invite: InviteTokenIn) -> None:
    """Refuses an invite link that has been used or has expired."""
    raise NotAvailable


@public.post("", status_code=204, dependencies=[Depends(csrf_check)])
async def sign_up(form: SignUpIn) -> None:
    """Uses an invite to make an account, and signs the person in."""
    raise NotAvailable
