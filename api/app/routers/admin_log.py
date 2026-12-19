"""The record of what admins did. Nothing can change it."""

from fastapi import APIRouter, Depends

from app.dependencies import require_admin
from app.ops.errors import NotAvailable
from app.schemas.admin_log import AdminLogOut
from app.schemas.pages import Page

router = APIRouter(
    prefix="/api/admin/log", tags=["admin log"], dependencies=[Depends(require_admin)]
)


@router.get("")
async def read_admin_log(page: Page = 1) -> AdminLogOut:
    raise NotAvailable
