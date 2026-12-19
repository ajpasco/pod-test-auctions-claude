"""Finding and removing ratings."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, require_admin
from app.ops.errors import NotAvailable
from app.schemas.admin_ratings import AdminRatingsOut
from app.schemas.fields import Id, ReasonIn
from app.schemas.pages import Page

router = APIRouter(
    prefix="/api/admin", tags=["admin ratings"], dependencies=[Depends(require_admin)]
)


@router.get("/accounts/{account_id}/ratings")
async def read_ratings_of_account(account_id: Id, page: Page = 1) -> AdminRatingsOut:
    raise NotAvailable


@router.post(
    "/ratings/{rating_id}/remove", status_code=204, dependencies=[Depends(csrf_check)]
)
async def remove_rating(rating_id: Id, form: ReasonIn) -> None:
    raise NotAvailable
