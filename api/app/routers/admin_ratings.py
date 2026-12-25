"""Finding and removing ratings."""

from fastapi import APIRouter, Depends

from app.admin import ratings
from app.dependencies import AdminUser, DbSession, csrf_check, require_admin
from app.schemas.admin_ratings import AdminRatingsOut
from app.schemas.fields import Id, ReasonIn
from app.schemas.pages import Page

router = APIRouter(
    prefix="/api/admin", tags=["admin ratings"], dependencies=[Depends(require_admin)]
)


@router.get("/accounts/{account_id}/ratings")
async def read_ratings_of_account(
    account_id: Id, db: DbSession, page: Page = 1
) -> AdminRatingsOut:
    """Each rating the profile counts, with its writer (D-24)."""
    found = await ratings.of_account(db, account_id, page)
    return AdminRatingsOut.model_validate(found, from_attributes=True)


@router.post(
    "/ratings/{rating_id}/remove", status_code=204, dependencies=[Depends(csrf_check)]
)
async def remove_rating(
    rating_id: Id, form: ReasonIn, db: DbSession, admin: AdminUser
) -> None:
    await ratings.remove(db, admin.id, rating_id, form.reason)
