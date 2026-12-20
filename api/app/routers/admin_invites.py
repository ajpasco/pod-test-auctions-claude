"""Inviting people."""

from fastapi import APIRouter, Depends

from app import tasks
from app.accounts import invites
from app.dependencies import AdminUser, DbSession, csrf_check, require_admin
from app.schemas.admin_invites import InviteIn, InviteOut

router = APIRouter(
    prefix="/api/admin/invites",
    tags=["admin invites"],
    dependencies=[Depends(require_admin)],
)


@router.post("", status_code=201, dependencies=[Depends(csrf_check)])
async def invite(form: InviteIn, db: DbSession, admin: AdminUser) -> InviteOut:
    """Emails a link to join, which works once, for 7 days."""
    made, job = await invites.invite(db, admin.id, form.email)
    await tasks.start(job)
    return InviteOut(email=form.email, expires_at=made.expires_at)
