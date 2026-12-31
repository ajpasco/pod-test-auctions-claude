"""Placing a maximum bid."""

from fastapi import APIRouter, Depends

from app import tasks
from app.auctions import bidding
from app.dependencies import (
    CurrentUser,
    DbSession,
    csrf_check,
    current_user,
    require_confirmed_email,
    require_not_admin,
    require_not_suspended,
)
from app.schemas.bids import BidIn, BidOut
from app.schemas.errors import BidFieldsRefusedOut, BidRefusedOut, ErrorOut
from app.schemas.fields import Id

router = APIRouter(
    prefix="/api/auctions/{auction_id}/bids",
    tags=["bids"],
    dependencies=[Depends(current_user)],
)

# The bid is saved by then, so a queue slower than this is left to the sweep, which starts the email
# within a minute.
QUEUE_SECONDS = 1


@router.post(
    "",
    status_code=201,
    # Every refusal but an ended session's names the address to report it to (REQ-18).
    responses={
        401: {"model": ErrorOut, "description": "Signed out"},
        "4XX": {
            "model": BidRefusedOut | BidFieldsRefusedOut,
            "description": "Refused",
        },
    },
    dependencies=[
        Depends(require_confirmed_email),
        Depends(require_not_suspended),
        Depends(require_not_admin),
        Depends(csrf_check),
    ],
)
async def place_bid(
    auction_id: Id, bid: BidIn, db: DbSession, user: CurrentUser
) -> BidOut:
    receipt = await bidding.place(
        db, auction_id, user.id, bid.maximum_cents, bid.client_token
    )
    # Only a saved bid has a receipt.
    await db.commit()
    for job in (receipt.outbid, receipt.ending_soon):
        if job:
            await tasks.start_or_leave(job, QUEUE_SECONDS, wanted=True, wait=0)
    return BidOut.model_validate(receipt, from_attributes=True)
