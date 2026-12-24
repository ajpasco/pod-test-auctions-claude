from typing import Annotated

from pydantic import AwareDatetime, BaseModel

from app.schemas.fields import says
from app.schemas.listing_photos import PhotoOut
from app.schemas.listings import (
    CategoryIn,
    CategoryOut,
    Description,
    LengthDays,
    ListingStatus,
    Location,
    StartingPrice,
    StartsAt,
    Title,
)


class DraftIn(BaseModel):
    """What the seller has filled in so far. An empty field is null. Previewing and publishing
    refuse a draft with gaps."""

    title: Title | None
    description: Description | None
    category: Annotated[CategoryIn, says("Choose a category.")] | None
    location: Location | None
    starting_price_cents: StartingPrice | None
    length_days: Annotated[LengthDays, says("Choose a length.")] | None
    starts_at: StartsAt | None


class DraftOut(BaseModel):
    id: int
    title: str | None
    description: str | None
    category: CategoryOut | None
    location: str | None
    starting_price_cents: int | None
    length_days: LengthDays | None
    starts_at: AwareDatetime | None
    photos: list[PhotoOut]


class PublishedOut(BaseModel):
    """A listing just after it was published."""

    lot_number: int
    title: str
    status: ListingStatus
    starts_at: AwareDatetime
