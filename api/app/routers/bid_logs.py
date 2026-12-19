"""The public bid log of an auction. It names nobody."""

from fastapi import APIRouter

from app.ops.errors import NotAvailable
from app.schemas.bid_logs import BidLogOut, SavedLogOut
from app.schemas.fields import Id

public = APIRouter(prefix="/api/auctions/{auction_id}/log", tags=["bid logs"])


@public.get("")
async def read_bid_log(auction_id: Id, before: Id | None = None) -> BidLogOut:
    """The newest entries, or the ones before `before`."""
    raise NotAvailable


@public.get("/file")
async def read_saved_log(auction_id: Id) -> SavedLogOut:
    """The whole log, as **Save log** downloads it."""
    raise NotAvailable
