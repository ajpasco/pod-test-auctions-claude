from typing import Literal

from pydantic import AwareDatetime, BaseModel, JsonValue

from app.schemas.listings import ListingStatus


class LogEntryOut(BaseModel):
    """One entry of an auction's public log. `hash` covers everything above it."""

    seq: int
    kind: Literal["opened", "bid", "extended", "revealed", "closed", "cancelled"]
    data: dict[str, JsonValue]
    previous: str
    hash: str


class BidLogOut(BaseModel):
    """Part of a log, newest entry first."""

    auction_id: int
    lot_number: int
    title: str
    status: ListingStatus
    bid_count: int
    entries: list[LogEntryOut]
    # Ask for the entries before this one next. Null once the first is here.
    earlier_than: int | None


class SavedLogOut(BaseModel):
    """A whole log, oldest entry first, with the recorded result: what **Save log** downloads and
    the verifier reads."""

    lot: int
    title: str
    status: ListingStatus
    saved_at: AwareDatetime
    # The recorded result, to compare with what the log gives. Null until the close.
    winner: int | None
    price: int | None
    # The address of the copy outside the app. Null until it is published.
    public_copy_url: str | None
    entries: list[LogEntryOut]
