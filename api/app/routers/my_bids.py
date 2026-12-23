"""Every lot the signed-in person bid on."""

from fastapi import APIRouter, Depends

from app.auctions import my_bids
from app.dependencies import CurrentUser, DbSession, current_user
from app.schemas.my_bids import MyBidsOut

router = APIRouter(
    prefix="/api/my-bids", tags=["my bids"], dependencies=[Depends(current_user)]
)


@router.get("")
async def read_my_bids(db: DbSession, user: CurrentUser) -> MyBidsOut:
    return MyBidsOut.model_validate(
        {"bids": await my_bids.of_bidder(db, user.id)}, from_attributes=True
    )
