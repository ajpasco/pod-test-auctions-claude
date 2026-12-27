from typing import Literal

from pydantic import AwareDatetime, BaseModel

from app.schemas.listing_photos import PhotoCopiesOut
from app.schemas.pages import ListPageOut


class MyBidOut(BaseModel):
    """A lot the person bid on, with their own highest maximum."""

    auction_id: int
    lot_number: int
    title: str
    photo: PhotoCopiesOut
    standing: Literal["leading", "outbid", "won", "lost", "cancelled"]
    price_cents: int
    maximum_cents: int
    ends_at: AwareDatetime
    order_id: int | None


class MyBidsOut(ListPageOut):
    bids: list[MyBidOut]
