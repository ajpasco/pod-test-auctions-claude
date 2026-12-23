"""The lots a person bid on, and where they stand on each (REQ-7 AC5)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db.models import Auction, AuctionBidder, Bid, Listing, Order
from app.listings import photos

Standing = Literal["leading", "outbid", "won", "lost", "cancelled"]


@dataclass(frozen=True)
class MyBid:
    """A lot the person bid on, with their own highest maximum."""

    auction_id: int
    lot_number: int | None
    title: str | None
    photo: photos.Copies | None
    standing: Standing
    price_cents: int
    maximum_cents: int
    ends_at: datetime
    # A won lot's order, which only its buyer is given.
    order_id: int | None = None


async def of_bidder(db: AsyncSession, user_id: int) -> list[MyBid]:
    """One row for each lot the person bid on, however many bids: the live ones first, ending
    soonest, then the rest, latest first. Only this person's own bids are read."""
    mine = (
        select(
            AuctionBidder.auction_id,
            AuctionBidder.bidder_number,
            func.max(Bid.maximum_cents).label("maximum_cents"),
        )
        .join(
            Bid,
            (Bid.auction_id == AuctionBidder.auction_id)
            & (Bid.bidder_number == AuctionBidder.bidder_number),
        )
        .where(AuctionBidder.user_id == user_id, AuctionBidder.bidder_number > 0)
        .group_by(AuctionBidder.auction_id, AuctionBidder.bidder_number)
        .subquery()
    )
    leading = aliased(Bid)
    live = Auction.status == "live"
    rows = (
        await db.execute(
            select(
                Auction,
                Listing,
                mine.c.bidder_number,
                mine.c.maximum_cents,
                leading.bidder_number,
                Order.buyer_id,
                Order.id,
            )
            .join(mine, mine.c.auction_id == Auction.id)
            .join(Listing, Listing.id == Auction.listing_id)
            .outerjoin(leading, leading.id == Auction.leading_bid_id)
            .outerjoin(Order, Order.auction_id == Auction.id)
            .order_by(
                ~live,
                case((live, Auction.ends_at)),
                Auction.ends_at.desc(),
                Auction.id,
            )
        )
    ).all()
    first_photos = await photos.first_of(db, [listing.id for _, listing, *_ in rows])
    return [
        MyBid(
            auction_id=auction.id,
            lot_number=listing.lot_number,
            title=listing.title,
            photo=first_photos.get(listing.id),
            standing=_standing(auction.status, number == leader, buyer_id == user_id),
            price_cents=auction.current_price_cents,
            maximum_cents=maximum,
            ends_at=auction.ends_at,
            order_id=order_id if buyer_id == user_id else None,
        )
        for auction, listing, number, maximum, leader, buyer_id, order_id in rows
    ]


def _standing(status: str, is_leading: bool, is_buyer: bool) -> Standing:
    """A closed lot is won by its buyer, whom the close chose. A live one is led by the bidder of
    its leading bid."""
    if status == "cancelled":
        return "cancelled"
    if status in ("sold", "unsold"):
        return "won" if is_buyer else "lost"
    return "leading" if is_leading else "outbid"
