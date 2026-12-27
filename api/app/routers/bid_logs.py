"""The public bid log of an auction. It names nobody."""

from typing import Literal

from fastapi import APIRouter

from app.dependencies import DbSession
from app.log import public_log
from app.schemas.bid_logs import BidLogOut, SavedLogOut
from app.schemas.fields import Id

public = APIRouter(prefix="/api/auctions/{auction_id}/log", tags=["bid logs"])


@public.get("")
async def read_bid_log(
    db: DbSession,
    auction_id: Id,
    before: Id | None = None,
    only: Literal["bids"] | None = None,
) -> BidLogOut:
    """The newest entries, or the ones before `before`. With `only=bids`, the lot's bid history:
    its bids, and on the first page of a closed lot the reveal that gives their maximums."""
    return BidLogOut.model_validate(
        await public_log.read_page(db, auction_id, before, only_bids=only == "bids"),
        from_attributes=True,
    )


@public.get("/file")
async def read_saved_log(db: DbSession, auction_id: Id) -> SavedLogOut:
    """The whole log, as **Save log** downloads it."""
    return SavedLogOut.model_validate(
        await public_log.read_whole(db, auction_id), from_attributes=True
    )
