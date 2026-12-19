from uuid import UUID

from pydantic import AwareDatetime, BaseModel


class BidIn(BaseModel):
    """A private maximum. A retry sends the same token and gets the first receipt back."""

    maximum_cents: int
    client_token: UUID


class BidOut(BaseModel):
    """The receipt of an accepted bid."""

    bid_number: int
    receipt_code: str
    maximum_cents: int
    price_cents: int
    bid_count: int
    is_leading: bool
    ends_at: AwareDatetime
    # Whether this bid came in the last two minutes and moved the end.
    extended: bool
