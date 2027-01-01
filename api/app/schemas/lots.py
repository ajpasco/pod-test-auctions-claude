from typing import Annotated, Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError

from app.schemas.fields import says
from app.schemas.listing_photos import PhotoCopiesOut
from app.schemas.listings import CategoryIn, CategoryOut, ListingStatus
from app.schemas.orders import OrderStatus
from app.schemas.pages import Page, PageOut

_WRONG_PRICES = "Enter a lowest price below the highest."
_CLOSED_ONLY = "That sort and status are only for closed lots."
PriceBound = Annotated[int, Field(ge=0, le=100_000_000_000), says(_WRONG_PRICES)]


class LotsQueryIn(BaseModel):
    """The view being browsed. `ending_soon` is within the hour, and `closed` is every lot that has
    ended or was cancelled. Only the closed view takes `recently_closed`, newest closed first, and
    `status`, repeated for each status wanted (REQ-25)."""

    show: Literal["live", "ending_soon", "scheduled", "closed"] = "live"
    sort: Literal[
        "ending_soon",
        "newest",
        "most_bids",
        "lowest_price",
        "highest_price",
        "recently_closed",
    ] = "ending_soon"
    status: list[Literal["sold", "unsold"]] = []
    category: CategoryIn | None = None
    lowest_price_cents: PriceBound | None = None
    highest_price_cents: PriceBound | None = None
    search: Annotated[str, Field(max_length=200)] = ""
    page: Page = 1

    @field_validator("highest_price_cents")
    @classmethod
    def _in_order(cls, value: int | None, info: ValidationInfo) -> int | None:
        lowest = info.data.get("lowest_price_cents")
        if value is not None and lowest is not None and lowest > value:
            raise PydanticCustomError("refused", _WRONG_PRICES)
        return value

    @model_validator(mode="after")
    def _closed_only(self) -> Self:
        if self.show != "closed" and (self.sort == "recently_closed" or self.status):
            raise PydanticCustomError("refused", _CLOSED_ONLY)
        return self


class LotCardOut(BaseModel):
    """A lot in a list. The price is the starting price until there is a bid."""

    auction_id: int
    lot_number: int
    title: str
    status: ListingStatus
    photo: PhotoCopiesOut
    price_cents: int
    bid_count: int
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    # Always false for a visitor.
    is_watched: bool
    # Null until it closes or is cancelled.
    closed_at: AwareDatetime | None


class LotsOut(PageOut):
    lots: list[LotCardOut]
    total: int
    # The database's clock, which countdowns follow.
    now: AwareDatetime


class LotViewerOut(BaseModel):
    """What a lot shows only to the signed-in person looking at it."""

    is_seller: bool
    standing: Literal["leading", "outbid", "won", "lost"] | None
    bidder_number: int | None
    # Their own highest maximum.
    maximum_cents: int | None
    # The lowest maximum they may enter, and the amount the field starts with.
    minimum_cents: int
    suggested_cents: int
    # How far a leader's raise may move the price, when their maximum is holding it down.
    raise_may_add_cents: int | None
    order_id: int | None
    # The order's status, so the lot offers Pay only while it awaits payment (BUG-171).
    order_status: OrderStatus | None


class LotOut(LotCardOut):
    description: str
    category: CategoryOut
    location: str
    photos: list[PhotoCopiesOut]
    # Null once the seller has deleted their account. The name then reads "Deleted user".
    seller_id: int | None
    seller_name: str
    starting_price_cents: int
    increment_cents: int
    closed_at: AwareDatetime | None
    winner_bidder_number: int | None
    removed_by_admin: bool
    # The database's clock, which the countdown follows.
    now: AwareDatetime
    # Null for a visitor.
    viewer: LotViewerOut | None
