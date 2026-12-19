"""Inviting people."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, require_admin
from app.ops.errors import NotAvailable
from app.schemas.admin_invites import InviteIn, InviteOut

router = APIRouter(
    prefix="/api/admin/invites",
    tags=["admin invites"],
    dependencies=[Depends(require_admin)],
)


@router.post("", status_code=201, dependencies=[Depends(csrf_check)])
async def invite(form: InviteIn) -> InviteOut:
    raise NotAvailable
