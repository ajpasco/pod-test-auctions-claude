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
    # How far a raise may move the price, when this leader's maximum is holding it down.
    raise_may_add_cents: int | None = None
    # STR-32 makes the first order.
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
    photos: list[photos.Copies]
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
    # The viewer's number is read with the auction, in one snapshot. A first bid saved meanwhile is
    # then either in both, or in neither (BUG-92).
    found = (
        await db.execute(
            select(Listing, Auction, User, AuctionBidder.bidder_number)
            .join(Auction, Auction.listing_id == Listing.id)
            .join(User, User.id == Listing.seller_id)
            .outerjoin(
                AuctionBidder,
                (AuctionBidder.auction_id == Auction.id)
                & (AuctionBidder.user_id == (viewer.id if viewer else None)),
            )
            .where(Listing.lot_number == lot_number, Listing.status == "published")
        )
    ).one_or_none()
    if found is None:
        raise LotNotFound
    listing, auction, seller, number = found
    starting_price = listing.starting_price_cents
    if starting_price is None:
        raise ListingHasGaps
    # A photo added since the listing was published can still be checking (BUG-93).
    copies = [
        photo.copies
        for photo in await photos.of_listing(db, listing.id)
        if photo.copies
    ]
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
        viewer=await _own_view(db, auction, starting_price, seller, viewer, number)
        if viewer
        else None,
    )


async def _own_view(
    db: AsyncSession,
    auction: Auction,
    starting_price: int,
    seller: User,
    viewer: User,
    number: int | None,
) -> OwnView:
    """`number` is the viewer's bidder number, read with the auction's row."""
    # Only bids the auction's row counts, so a bid placed meanwhile does not mix two moments.
    maximums = await highest_maximums(db, auction.id, auction.bid_count)
    if viewer.id == seller.id:
        number = None
    return OwnView(
        is_seller=viewer.id == seller.id,
        standing=_standing(maximums, starting_price, number, auction.status),
        bidder_number=number,
        maximum_cents=next(
            (each.maximum_cents for each in maximums if each.bidder == number), None
        ),
        minimum_cents=lowest_next(maximums, starting_price, number),
        suggested_cents=suggested_next(maximums, starting_price, number),
        raise_may_add_cents=raise_may_add(maximums, starting_price, number)
        if auction.status == "live"
        else None,
    )


def raise_may_add(
    maximums: list[Maximum], starting_price: int, number: int | None
) -> int | None:
    """When this bidder leads and their own maximum keeps the price below a full increment over the
    next maximum, the most a raise can move the price. Any raise is at least that full step."""
    if number is None or not maximums:
        return None
    leader, price = standing(maximums, starting_price)
    others = [each.maximum_cents for each in maximums if each.bidder != number]
    if leader != number or not others:
        return None
    second = max(others)
    full_step = second + increment(second)
    return full_step - price if price < full_step else None


def _standing(
    maximums: list[Maximum], starting_price: int, number: int | None, status: str
) -> Literal["leading", "outbid"] | None:
    """Whether a bidder leads a live auction. STR-32 says who won."""
    if status != "live" or number is None or not maximums:
        return None
    is_leading = standing(maximums, starting_price).leader == number
    return "leading" if is_leading else "outbid"
