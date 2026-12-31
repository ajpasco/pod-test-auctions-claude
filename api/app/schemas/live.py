"""The messages of the live connection, `/ws`. They are not in openapi.json, which holds HTTP only."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field

from app.schemas.fields import Id
from app.schemas.listings import ListingStatus


class FollowIn(BaseModel):
    """What a browser sends: the lots to follow, in place of any before. The first message of a
    signed-in browser also carries its ticket."""

    auction_ids: Annotated[list[Id], Field(max_length=100)]
    ticket: str | None = None


class LiveLotOut(BaseModel):
    """A lot's whole current state, never a change."""

    auction_id: int
    status: ListingStatus
    price_cents: int
    bid_count: int
    ends_at: AwareDatetime
    # The increment at this price, and the start (STR-82).
    increment_cents: int
    starts_at: AwareDatetime
    # The viewer's own, when they showed a ticket and have bid.
    standing: Literal["leading", "outbid", "won", "lost"] | None


class NoticesOut(BaseModel):
    """Sent to a signed-in person's pages when a notice of theirs is written: load the list again.
    It says nothing more, not even which notice (REQ-23 AC9)."""

    notices: Literal[True] = True
