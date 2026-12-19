"""The signed-in person's own account."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, current_user
from app.ops.errors import NotAvailable
from app.schemas.account import DeleteAccountIn

router = APIRouter(
    prefix="/api/account", tags=["account"], dependencies=[Depends(current_user)]
)


@router.post("/delete", status_code=204, dependencies=[Depends(csrf_check)])
async def delete_account(form: DeleteAccountIn) -> None:
    """Erases the account, or refuses while something is unsettled."""
    raise NotAvailable
