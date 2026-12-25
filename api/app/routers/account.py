"""The signed-in person's own account."""

from fastapi import APIRouter, Depends, Response

from app.accounts import deletion
from app.dependencies import CurrentUser, DbSession, csrf_check, current_user
from app.routers.auth import COOKIE
from app.schemas.account import DeleteAccountIn

router = APIRouter(
    prefix="/api/account", tags=["account"], dependencies=[Depends(current_user)]
)


@router.post("/delete", status_code=204, dependencies=[Depends(csrf_check)])
async def delete_account(
    form: DeleteAccountIn, db: DbSession, user: CurrentUser, response: Response
) -> None:
    """Erases the account, or refuses while something is unsettled."""
    await deletion.delete_account(db, user, form.password)
    response.delete_cookie(COOKIE, httponly=True, secure=True, samesite="lax")
