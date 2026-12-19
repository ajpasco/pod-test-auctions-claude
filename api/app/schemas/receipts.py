from pydantic import AwareDatetime, BaseModel

from app.schemas.bid_logs import LogEntryOut
from app.schemas.listings import ListingStatus


class ReceiptOut(BaseModel):
    """The bid a receipt code belongs to."""

    auction_id: int
    lot_number: int
    title: str
    status: ListingStatus
    ends_at: AwareDatetime
    bid_number: int
    code: str
    accepted_at: AwareDatetime
    entry: LogEntryOut
    # Null while sealed, except to the bidder.
    maximum_cents: int | None


class SavedReceiptOut(BaseModel):
    code: str
    lot_number: int
    title: str


class SavedReceiptsOut(BaseModel):
    """The signed-in bidder's own receipts, newest first."""

    receipts: list[SavedReceiptOut]
