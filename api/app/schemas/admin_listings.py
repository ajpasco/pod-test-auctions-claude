from typing import Annotated

from pydantic import BaseModel, Field

from app.schemas.listing_photos import PhotoCopiesOut
from app.schemas.listings import ListingStatus
from app.schemas.pages import Page, PageOut


class AdminListingsQueryIn(BaseModel):
    """A title or a lot number."""

    search: Annotated[str, Field(max_length=200)] = ""
    page: Page = 1


class AdminListingOut(BaseModel):
    id: int
    lot_number: int
    title: str
    status: ListingStatus
    price_cents: int
    bid_count: int
    seller_name: str
    # None while a photo added since publishing is checking, or once it was refused (BUG-93).
    photo: PhotoCopiesOut | None


class AdminListingsOut(PageOut):
    listings: list[AdminListingOut]
