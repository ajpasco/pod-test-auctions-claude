"""What a live message says about a lot: its whole current state, the same for everyone. Never who
leads, a maximum or an account (REQ-5 AC3, REQ-15)."""

from collections.abc import Collection
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Listing

# The most lots one page may follow.
MOST_LOTS = 100
LotNumber = Annotated[int, Field(ge=1, le=2**63 - 1)]


class FollowIn(BaseModel):
    """What a page sends: the lots it shows. Each message replaces the last."""

    model_config = ConfigDict(extra="forbid", strict=True)

    lots: Annotated[list[LotNumber], Field(max_length=MOST_LOTS)]


class LotStateOut(BaseModel):
    lot_number: int
    status: Literal["scheduled", "live", "sold", "unsold", "cancelled"]
    price_cents: int
    bid_count: int
    ends_at: AwareDatetime


async def auctions_of(
    db: AsyncSession, lot_numbers: Collection[int]
) -> dict[int, int] | None:
    """Each published lot's auction ID, or None when any of the numbers is not a published lot."""
    rows = await db.execute(
        select(Listing.lot_number, Auction.id)
        .join(Auction, Auction.listing_id == Listing.id)
        .where(Listing.lot_number.in_(lot_numbers), Listing.status == "published")
    )
    found = {number: auction_id for number, auction_id in rows}
    if found.keys() != set(lot_numbers):
        return None
    return {auction_id: number for number, auction_id in found.items() if number}


async def read(db: AsyncSession, auction_ids: Collection[int]) -> dict[int, str]:
    """Each auction's state as a message, by auction ID."""
    rows = await db.execute(
        select(Auction, Listing.lot_number)
        .join(Listing, Listing.id == Auction.listing_id)
        .where(Auction.id.in_(auction_ids))
    )
    return {
        auction.id: LotStateOut(
            lot_number=number,
            status=auction.status,
            price_cents=auction.current_price_cents,
            bid_count=auction.bid_count,
            ends_at=auction.ends_at,
        ).model_dump_json()
        for auction, number in rows
        if number is not None
    }
