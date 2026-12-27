from pydantic import AwareDatetime, BaseModel

from app.schemas.listing_photos import PhotoCopiesOut
from app.schemas.listings import ListingStatus
from app.schemas.orders import OrderStatus
from app.schemas.pages import ListPageOut


class MyListingOut(BaseModel):
    """A listing the person published."""

    id: int
    lot_number: int
    title: str
    photo: PhotoCopiesOut
    status: ListingStatus
    price_cents: int
    bid_count: int
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    # Whether it can still be edited or cancelled.
    can_change: bool
    order_id: int | None
    order_status: OrderStatus | None


class MyListingsOut(ListPageOut):
    listings: list[MyListingOut]
