"""Finding, suspending and restoring accounts."""

from fastapi import APIRouter, Depends

from app.admin import accounts
from app.dependencies import AdminUser, DbSession, csrf_check, require_admin
from app.schemas.admin_accounts import (
    AccountSearchIn,
    AdminAccountOut,
    AdminAccountsOut,
)
from app.schemas.fields import Id, ReasonIn

router = APIRouter(
    prefix="/api/admin/accounts",
    tags=["admin accounts"],
    dependencies=[Depends(require_admin)],
)


@router.post("/search", dependencies=[Depends(csrf_check)])
async def find_accounts(search: AccountSearchIn, db: DbSession) -> AdminAccountsOut:
    """A POST, so that a name or an email is never in an address."""
    found = await accounts.find(db, search.search, search.page)
    return AdminAccountsOut.model_validate(found, from_attributes=True)


@router.post("/{account_id}/suspend", dependencies=[Depends(csrf_check)])
async def suspend_account(
    account_id: Id, form: ReasonIn, db: DbSession, admin: AdminUser
) -> AdminAccountOut:
    row = await accounts.suspend(db, admin.id, account_id, form.reason)
    return AdminAccountOut.model_validate(row, from_attributes=True)


@router.post("/{account_id}/restore", dependencies=[Depends(csrf_check)])
async def restore_account(
    account_id: Id, form: ReasonIn, db: DbSession, admin: AdminUser
) -> AdminAccountOut:
    row = await accounts.restore(db, admin.id, account_id, form.reason)
    return AdminAccountOut.model_validate(row, from_attributes=True)
