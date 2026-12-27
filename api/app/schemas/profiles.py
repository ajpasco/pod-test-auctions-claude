from pydantic import AwareDatetime, BaseModel, Field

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
    ends_at: AwareDatetime


class ProfileOut(BaseModel):
    """What everyone can see of an account."""

    account_id: int
    display_name: str
    # Null with no ratings.
    average_stars: float | None
    rating_count: int
    # Only for an admin: anyone else gets no such field, not a zero (REQ-8 AC4).
    unpaid_order_count: int | None = Field(
        default=None, exclude_if=lambda count: count is None
    )
    comments: list[CommentOut]
    listings: list[ProfileListingOut]
    # The listings' page, of how many, and how many listings there are: only when a page was asked
    # for. Without `page`, every listing comes and these are left out, as before (REQ-21 AC3).
    page: int | None = Field(default=None, exclude_if=lambda page: page is None)
    pages: int | None = Field(default=None, exclude_if=lambda pages: pages is None)
    total: int | None = Field(default=None, exclude_if=lambda total: total is None)
