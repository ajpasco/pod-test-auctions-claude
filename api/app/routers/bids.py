"""Placing a maximum bid."""

from fastapi import APIRouter, Depends

from app.dependencies import (
    csrf_check,
    current_user,
    require_confirmed_email,
    require_not_suspended,
)
from app.ops.errors import NotAvailable
from app.schemas.bids import BidIn, BidOut
from app.schemas.fields import Id

router = APIRouter(
    prefix="/api/auctions/{auction_id}/bids",
    tags=["bids"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "",
    status_code=201,
    dependencies=[
        Depends(require_confirmed_email),
        Depends(require_not_suspended),
        Depends(csrf_check),
    ],
)
async def place_bid(auction_id: Id, bid: BidIn) -> BidOut:
    raise NotAvailable
