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


class SavedLogEntryOut(LogEntryOut):
    """An entry of the saved file. It also names its lot, which its fingerprint covers, and a bid
    carries its receipt code (REQ-19 AC2, REQ-20 AC1)."""

    lot: int
    # Null for every kind but a bid.
    code: str | None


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
    # The lot's starting price in cents, in every status.
    start: int
    # The recorded winner, to compare with what the log gives. Null unless sold.
    winner: int | None
    # The price the lot shows, in cents: the current price while live, the final price once sold.
    # Null while scheduled, unsold or cancelled (REQ-20 AC2).
    price: int | None
    # The address of the copy outside the app. Null until it is published.
    public_copy_url: str | None
    entries: list[SavedLogEntryOut]
