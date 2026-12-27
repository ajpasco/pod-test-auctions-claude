"""Every listing the signed-in person published."""

from fastapi import APIRouter, Depends

from app.dependencies import CurrentUser, DbSession, current_user
from app.listings import my_listings
from app.schemas.my_listings import MyListingsOut
from app.schemas.pages import Page

router = APIRouter(
    prefix="/api/my-listings",
    tags=["my listings"],
    dependencies=[Depends(current_user)],
)


@router.get("")
async def read_my_listings(
    db: DbSession, user: CurrentUser, page: Page | None = None
) -> MyListingsOut:
    """The listings the person published, 24 a page. Without `page`, every one, as the last
    release's front end asks (REQ-21 AC3)."""
    return MyListingsOut.model_validate(
        await my_listings.of_seller(db, user.id, page), from_attributes=True
    )
