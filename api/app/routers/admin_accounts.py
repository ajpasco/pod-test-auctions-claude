"""Finding, suspending and restoring accounts."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, require_admin
from app.ops.errors import NotAvailable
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
async def find_accounts(search: AccountSearchIn) -> AdminAccountsOut:
    """A POST, so that a name or an email is never in an address."""
    raise NotAvailable


@router.post("/{account_id}/suspend", dependencies=[Depends(csrf_check)])
async def suspend_account(account_id: Id, form: ReasonIn) -> AdminAccountOut:
    raise NotAvailable


@router.post("/{account_id}/restore", dependencies=[Depends(csrf_check)])
async def restore_account(account_id: Id, form: ReasonIn) -> AdminAccountOut:
    raise NotAvailable
