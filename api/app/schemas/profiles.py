from pydantic import BaseModel, Field

from app.schemas.listing_photos import PhotoCopiesOut
from app.schemas.listings import ListingStatus


class CommentOut(BaseModel):
    """A rating's comment. It says the month and not the lot or its writer, so that it ties no name
    to a bidder number (REQ-9 AC2)."""

    stars: int
    comment: str
    month: str = Field(examples=["2026-12"])


class ProfileListingOut(BaseModel):
    lot_number: int
    title: str
    photo: PhotoCopiesOut
    status: ListingStatus
    price_cents: int
    bid_count: int


class ProfileOut(BaseModel):
    """What everyone can see of an account."""

    account_id: int
    display_name: str
    # Null with no ratings.
    average_stars: float | None
    rating_count: int
    unpaid_order_count: int
    comments: list[CommentOut]
    listings: list[ProfileListingOut]
