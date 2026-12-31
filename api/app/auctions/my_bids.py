"""The lots a person bid on, and where they stand on each (REQ-7 AC5)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db.models import Auction, AuctionBidder, Bid, Listing, Order
from app.listings import photos
from app.listings.browse import PAGE_SIZE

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
    # A won lot's order and its status, which only its buyer is given.
    order_id: int | None = None
    order_status: str | None = None


@dataclass(frozen=True)
class MyBidsPage:
    bids: list[MyBid]
    # The page asked for, or None when every lot was asked for at once (REQ-21 AC3).
    page: int | None
    pages: int
    total: int


async def of_bidder(
    db: AsyncSession, user_id: int, page: int | None = None
) -> MyBidsPage:
    """One row for each lot the person bid on, however many bids, 24 a page, or every one when
    `page` is None: the live ones first, ending soonest, then the rest, latest first. A page past
    the last is empty. Only this person's own bids are read."""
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
    query = (
        select(
            Auction,
            Listing,
            mine.c.bidder_number,
            mine.c.maximum_cents,
            leading.bidder_number,
            Order.buyer_id,
            Order.id,
            Order.status,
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
    if page is not None:
        query = query.limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE)
    rows = (await db.execute(query)).all()
    first_photos = await photos.first_of(db, [listing.id for _, listing, *_ in rows])
    bids = [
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
            order_status=order_status if buyer_id == user_id else None,
        )
        for (
            auction,
            listing,
            number,
            maximum,
            leader,
            buyer_id,
            order_id,
            order_status,
        ) in rows
    ]
    if page is None:
        return MyBidsPage(bids, None, 1, len(bids))
    total = await db.scalar(select(func.count()).select_from(mine)) or 0
    return MyBidsPage(bids, page, max(1, -(-total // PAGE_SIZE)), total)


def _standing(status: str, is_leading: bool, is_buyer: bool) -> Standing:
    """A closed lot is won by its buyer, whom the close chose. A live one is led by the bidder of
    its leading bid."""
    if status == "cancelled":
        return "cancelled"
    if status in ("sold", "unsold"):
        return "won" if is_buyer else "lost"
    return "leading" if is_leading else "outbid"
