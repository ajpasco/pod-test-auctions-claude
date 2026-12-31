from typing import Annotated, Literal

from pydantic import AfterValidator, AwareDatetime, BaseModel, BeforeValidator, Field

from app.schemas.fields import says
from app.schemas.listing_photos import PhotoOut

# The one list, in the order of the category row and the Sell form (REQ-28 AC6).
Category = Literal["Watches", "Cameras", "Design", "Fashion", "Cars", "Music", "Other"]
# The old names that are not new ones. For one release the API still takes them (REQ-31 AC1).
OldCategory = Literal[
    "Furniture", "Lighting", "Art", "Audio", "Instruments", "Bicycles"
]
NEW_NAMES: dict[str, Category] = {
    "Furniture": "Design",
    "Lighting": "Design",
    "Art": "Design",
    "Audio": "Music",
    "Instruments": "Music",
    "Bicycles": "Other",
}


def _renamed(category: object) -> object:
    return NEW_NAMES.get(category, category) if isinstance(category, str) else category


# A category as a request gives it: a new name, or an old one taken as its new name.
CategoryIn = Annotated[Literal[Category, OldCategory], AfterValidator(_renamed)]
# A stored category as an answer gives it. While a release goes out, the last one can still
# write an old name after the revision has run, and the answer still names the new one.
CategoryOut = Annotated[Category, BeforeValidator(_renamed)]
LengthDays = Literal[1, 3, 5, 7]
ListingStatus = Literal["scheduled", "live", "sold", "unsold", "cancelled"]

Title = Annotated[
    str,
    Field(max_length=80, pattern=r"\S"),
    says("Enter a title of up to 80 characters."),
]
Description = Annotated[
    str,
    Field(max_length=2000, pattern=r"\S"),
    says("Enter a description of up to 2,000 characters."),
]
# A city and state, such as "Salem, OR": words before one comma and words after it (REQ-2 AC1,
# D-20; BUG-390). `listings.rules` holds a draft saved before this rule to it at publishing.
CITY_AND_STATE = r"^[^,]*\S[^,]*,[^,]*\S[^,]*$"
Location = Annotated[
    str,
    Field(max_length=60, pattern=CITY_AND_STATE),
    says("Enter the item's city and state."),
]
StartingPrice = Annotated[
    int, Field(ge=100, le=1_000_000), says("Enter a price from $1 to $10,000.")
]
# The database's clock decides whether it is within 7 days.
StartsAt = Annotated[AwareDatetime, says("Choose a time within the next 7 days.")]


class ListingIn(BaseModel):
    """Every field of a listing that is for sale. An empty start means now."""

    title: Title
    description: Description
    category: Annotated[CategoryIn, says("Choose a category.")]
    location: Location
    starting_price_cents: StartingPrice
    length_days: Annotated[LengthDays, says("Choose a length.")]
    starts_at: StartsAt | None = None


class ListingOut(BaseModel):
    """A listing as its seller edits it. The price, length and start are locked once it is live."""

    id: int
    lot_number: int
    status: ListingStatus
    title: str
    description: str
    category: CategoryOut
    location: str
    starting_price_cents: int
    length_days: LengthDays
    starts_at: AwareDatetime
    bid_count: int
    terms_locked: bool
    photos: list[PhotoOut]
