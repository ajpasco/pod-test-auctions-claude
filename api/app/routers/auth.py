"""Signing in and out."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, current_user
from app.ops.errors import NotAvailable
from app.schemas.auth import SignInIn

public = APIRouter(prefix="/api/auth", tags=["auth"])
router = APIRouter(
    prefix="/api/auth", tags=["auth"], dependencies=[Depends(current_user)]
)


@public.post("/sign-in", status_code=204, dependencies=[Depends(csrf_check)])
async def sign_in(credentials: SignInIn) -> None:
    """Starts a session, in a cookie."""
    raise NotAvailable


@router.post("/sign-out", status_code=204, dependencies=[Depends(csrf_check)])
async def sign_out() -> None:
    """Ends this session on the server."""
    raise NotAvailable
