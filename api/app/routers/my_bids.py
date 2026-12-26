"""Every lot the signed-in person bid on."""

from fastapi import APIRouter, Depends

from app.auctions import my_bids
from app.dependencies import CurrentUser, DbSession, current_user
from app.schemas.my_bids import MyBidsOut
from app.schemas.pages import Page

router = APIRouter(
    prefix="/api/my-bids", tags=["my bids"], dependencies=[Depends(current_user)]
)


@router.get("")
async def read_my_bids(
    db: DbSession, user: CurrentUser, page: Page | None = None
) -> MyBidsOut:
    """The lots the person bid on, 24 a page. Without `page`, every one, as the last release's
    front end asks (REQ-21 AC3)."""
    return MyBidsOut.model_validate(
        await my_bids.of_bidder(db, user.id, page), from_attributes=True
    )
