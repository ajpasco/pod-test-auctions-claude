"""What a live message says about a lot: its whole current state, the same for everyone. Never who
leads, a maximum or an account (REQ-5 AC3, REQ-15). A bidder who showed a ticket also gets where
they themselves stand, and no one else's (REQ-5 AC1, AC5)."""

from collections.abc import Collection
from typing import Annotated, Literal, NamedTuple

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.auctions.increments import increment
from app.db.models import Auction, AuctionBidder, Bid, Listing

# The most lots one page may follow.
MOST_LOTS = 100
LotNumber = Annotated[int, Field(ge=1, le=2**63 - 1)]


class FollowIn(BaseModel):
    """What a page sends: the lots it shows. Each message replaces the last."""

    model_config = ConfigDict(extra="forbid", strict=True)

    lots: Annotated[list[LotNumber], Field(max_length=MOST_LOTS)]
    # Taken from a page's first message only. A wrong one gets the public messages.
    ticket: Annotated[str, Field(max_length=256)] | None = None


class LotStateOut(BaseModel):
    lot_number: int
    status: Literal["scheduled", "live", "sold", "unsold", "cancelled"]
    price_cents: int
    bid_count: int
    ends_at: AwareDatetime
    # The step a bid must rise by at this price (BUG-190), and the start, which a scheduled lot's
    # edit can move (BUG-128).
    increment_cents: int
    starts_at: AwareDatetime


class OwnLotStateOut(LotStateOut):
    """A bidder's own message: the lot's state, its title for a notice, and where they stand."""

    title: str
    standing: Literal["leading", "outbid"]


class Lot(NamedTuple):
    """A lot's state as read once, with what it takes to tell each bidder where they stand."""

    state: LotStateOut
    public: str
    title: str
    leader: int | None
    bidders: frozenset[int]

    def message_for(self, user_id: int | None) -> str:
        """The public message, or the user's own while the lot is live and they have bid on it."""
        if (
            user_id is None
            or user_id not in self.bidders
            or self.state.status != "live"
        ):
            return self.public
        return OwnLotStateOut(
            **self.state.model_dump(),
            title=self.title,
            standing="leading" if user_id == self.leader else "outbid",
        ).model_dump_json()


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


async def own_auctions(db: AsyncSession, user_id: int) -> set[int]:
    """The live auctions the user has bid on, which their pages follow wherever they are."""
    rows = await db.scalars(
        select(AuctionBidder.auction_id)
        .join(Auction, Auction.id == AuctionBidder.auction_id)
        .where(
            AuctionBidder.user_id == user_id,
            AuctionBidder.bidder_number > 0,
            Auction.status == "live",
        )
        .order_by(Auction.ends_at)
        .limit(MOST_LOTS)
    )
    return set(rows)


async def read(db: AsyncSession, auction_ids: Collection[int]) -> dict[int, Lot]:
    """Each auction's state, by auction ID. The leader is read with the price, in one row."""
    leader = aliased(AuctionBidder)
    rows = await db.execute(
        select(Auction, Listing.lot_number, Listing.title, leader.user_id)
        .join(Listing, Listing.id == Auction.listing_id)
        .outerjoin(Bid, Bid.id == Auction.leading_bid_id)
        .outerjoin(
            leader,
            (leader.auction_id == Bid.auction_id)
            & (leader.bidder_number == Bid.bidder_number),
        )
        .where(Auction.id.in_(auction_ids))
    )
    bidders: dict[int, set[int]] = {}
    for auction_id, user_id in await db.execute(
        select(AuctionBidder.auction_id, AuctionBidder.user_id).where(
            AuctionBidder.auction_id.in_(auction_ids),
            AuctionBidder.bidder_number > 0,
        )
    ):
        if user_id is not None:
            bidders.setdefault(auction_id, set()).add(user_id)
    lots: dict[int, Lot] = {}
    for auction, number, title, leader_id in rows:
        if number is None:
            continue
        state = LotStateOut(
            lot_number=number,
            status=auction.status,
            price_cents=auction.current_price_cents,
            bid_count=auction.bid_count,
            ends_at=auction.ends_at,
            increment_cents=increment(auction.current_price_cents),
            starts_at=auction.starts_at,
        )
        lots[auction.id] = Lot(
            state,
            state.model_dump_json(),
            title or "",
            leader_id,
            frozenset(bidders.get(auction.id, ())),
        )
    return lots
