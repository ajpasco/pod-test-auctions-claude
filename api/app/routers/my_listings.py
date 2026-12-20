"""Every listing the signed-in person published."""

from fastapi import APIRouter, Depends

from app.dependencies import CurrentUser, DbSession, current_user
from app.listings import my_listings
from app.schemas.my_listings import MyListingsOut

router = APIRouter(
    prefix="/api/my-listings",
    tags=["my listings"],
    dependencies=[Depends(current_user)],
)


@router.get("")
async def read_my_listings(db: DbSession, user: CurrentUser) -> MyListingsOut:
    return MyListingsOut.model_validate(
        {"listings": await my_listings.of_seller(db, user.id)}, from_attributes=True
    )
