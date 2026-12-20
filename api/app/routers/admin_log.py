"""The record of what admins did. Nothing can change it."""

from fastapi import APIRouter, Depends

from app.admin import log_view
from app.dependencies import DbSession, require_admin
from app.schemas.admin_log import AdminLogOut
from app.schemas.pages import Page

router = APIRouter(
    prefix="/api/admin/log", tags=["admin log"], dependencies=[Depends(require_admin)]
)


@router.get("")
async def read_admin_log(db: DbSession, page: Page = 1) -> AdminLogOut:
    return AdminLogOut.model_validate(
        await log_view.read(db, page), from_attributes=True
    )
