"""One lot, as everyone sees it, and what it shows only to the person looking (REQ-14 AC4)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.bidding import highest_maximums
from app.auctions.clock import db_now
from app.auctions.errors import ListingHasGaps
from app.auctions.increments import increment
from app.auctions.price import Maximum, lowest_next, standing, suggested_next
from app.db.models import Auction, AuctionBidder, Listing, User
from app.listings import photos
from app.listings.errors import LotNotFound


@dataclass(frozen=True)
class OwnView:
    """What only this signed-in person is told."""

    is_seller: bool
    standing: Literal["leading", "outbid"] | None
    bidder_number: int | None
    maximum_cents: int | None
    minimum_cents: int
    suggested_cents: int
    # STR-26 works it out, and STR-32 makes the first order.
    raise_may_add_cents: int | None = None
    order_id: int | None = None


@dataclass(frozen=True)
class Lot:
    auction_id: int
    lot_number: int | None
    title: str | None
    status: str
    photo: photos.Copies | None
    price_cents: int
    bid_count: int
    starts_at: datetime
    ends_at: datetime
    description: str | None
    category: str | None
    location: str | None
    photos: list[photos.Copies | None]
    seller_id: int | None
    seller_name: str
    starting_price_cents: int
    increment_cents: int
    closed_at: datetime | None
    now: datetime
    viewer: OwnView | None
    # Nobody can watch a lot until STR-38, win one until STR-32 or remove one until STR-48.
    is_watched: bool = False
    winner_bidder_number: int | None = None
    removed_by_admin: bool = False


async def read(db: AsyncSession, lot_number: int, viewer: User | None) -> Lot:
    """The published lot with this number. Raises LotNotFound."""
    found = (
        await db.execute(
            select(Listing, Auction, User)
            .join(Auction, Auction.listing_id == Listing.id)
            .join(User, User.id == Listing.seller_id)
            .where(Listing.lot_number == lot_number, Listing.status == "published")
        )
    ).one_or_none()
    if found is None:
        raise LotNotFound
    listing, auction, seller = found
    starting_price = listing.starting_price_cents
    if starting_price is None:
        raise ListingHasGaps
    copies = [photo.copies for photo in await photos.of_listing(db, listing.id)]
    return Lot(
        auction_id=auction.id,
        lot_number=listing.lot_number,
        title=listing.title,
        status=auction.status,
        photo=copies[0],
        price_cents=auction.current_price_cents,
        bid_count=auction.bid_count,
        starts_at=auction.starts_at,
        ends_at=auction.ends_at,
        description=listing.description,
        category=listing.category,
        location=listing.location,
        photos=copies,
        seller_id=None if seller.deleted_at else seller.id,
        seller_name=seller.display_name or "Deleted user",
        starting_price_cents=starting_price,
        increment_cents=increment(auction.current_price_cents),
        closed_at=auction.closed_at,
        now=await db_now(db),
        viewer=await _own_view(db, auction, starting_price, seller, viewer)
        if viewer
        else None,
    )


async def _own_view(
    db: AsyncSession, auction: Auction, starting_price: int, seller: User, viewer: User
) -> OwnView:
    # Only bids the auction's row counts, so a bid placed meanwhile does not mix two moments.
    maximums = await highest_maximums(db, auction.id, auction.bid_count)
    number = None
    if viewer.id != seller.id:
        number = await db.scalar(
            select(AuctionBidder.bidder_number).where(
                AuctionBidder.auction_id == auction.id,
                AuctionBidder.user_id == viewer.id,
            )
        )
    return OwnView(
        is_seller=viewer.id == seller.id,
        standing=_standing(maximums, starting_price, number, auction.status),
        bidder_number=number,
        maximum_cents=next(
            (each.maximum_cents for each in maximums if each.bidder == number), None
        ),
        minimum_cents=lowest_next(maximums, starting_price, number),
        suggested_cents=suggested_next(maximums, starting_price, number),
    )


def _standing(
    maximums: list[Maximum], starting_price: int, number: int | None, status: str
) -> Literal["leading", "outbid"] | None:
    """Whether a bidder leads a live auction. STR-32 says who won."""
    if status != "live" or number is None or not maximums:
        return None
    is_leading = standing(maximums, starting_price).leader == number
    return "leading" if is_leading else "outbid"
