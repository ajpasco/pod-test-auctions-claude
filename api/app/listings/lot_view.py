"""One lot, as everyone sees it, and what it shows only to the person looking (REQ-14 AC4)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import exists, false, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.bidding import highest_maximums
from app.auctions.clock import db_now
from app.auctions.errors import ListingHasGaps
from app.auctions.increments import increment
from app.auctions.leader_raise import raise_may_add
from app.auctions.price import Maximum, lowest_next, standing, suggested_next
from app.db.models import AdminAction, Auction, AuctionBidder, Bid, Listing, Order, User
from app.listings import photos
from app.listings.browse import is_watched
from app.listings.errors import LotNotFound


@dataclass(frozen=True)
class OwnView:
    """What only this signed-in person is told."""

    is_seller: bool
    standing: Literal["leading", "outbid", "won", "lost"] | None
    bidder_number: int | None
    maximum_cents: int | None
    minimum_cents: int
    suggested_cents: int
    # How far a raise may move the price, when this leader's maximum is holding it down.
    raise_may_add_cents: int | None = None
    # The winner's order, once the auction is sold, and its status.
    order_id: int | None = None
    order_status: str | None = None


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
    # Whether the person looking watches it. Always false for a visitor.
    is_watched: bool = False
    # Set once it is sold.
    winner_bidder_number: int | None = None
    removed_by_admin: bool = False


async def read(db: AsyncSession, lot_number: int, viewer: User | None) -> Lot:
    """The published lot with this number. Raises LotNotFound."""
    # The viewer's number is read with the auction, in one snapshot. A first bid saved meanwhile is
    # then either in both, or in neither (BUG-92).
    found = (
        await db.execute(
            select(
                Listing,
                Auction,
                User,
                AuctionBidder.bidder_number,
                is_watched(viewer.id if viewer else None),
            )
            .join(Auction, Auction.listing_id == Listing.id)
            .join(User, User.id == Listing.seller_id)
            .outerjoin(
                AuctionBidder,
                (AuctionBidder.auction_id == Auction.id)
                # A visitor has no number. Comparing with None would find every bidder row a
                # deleted account left empty (BUG-104).
                & (AuctionBidder.user_id == viewer.id if viewer else false()),
            )
            .where(Listing.lot_number == lot_number, Listing.status == "published")
        )
    ).one_or_none()
    if found is None:
        raise LotNotFound
    listing, auction, seller, number, watched = found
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
        winner_bidder_number=await _winner(db, auction),
        removed_by_admin=await _removed_by_admin(db, auction),
        now=await db_now(db),
        is_watched=watched,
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
    order = None
    if auction.status == "sold" and number is not None:
        order = (
            await db.execute(
                select(Order.id, Order.status).where(
                    Order.auction_id == auction.id, Order.buyer_id == viewer.id
                )
            )
        ).one_or_none()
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
        order_id=order.id if order else None,
        order_status=order.status if order else None,
    )


async def _winner(db: AsyncSession, auction: Auction) -> int | None:
    """The winner's bidder number: the bid that led at the close."""
    if auction.status != "sold":
        return None
    return await db.scalar(
        select(Bid.bidder_number).where(Bid.id == auction.leading_bid_id)
    )


async def _removed_by_admin(db: AsyncSession, auction: Auction) -> bool:
    """Whether an admin's removal cancelled it (REQ-11 AC4). The admin log says so; the reason
    stays there."""
    if auction.status != "cancelled":
        return False
    return bool(
        await db.scalar(
            select(
                exists().where(
                    AdminAction.action == "remove_listing",
                    AdminAction.listing_id == auction.listing_id,
                )
            )
        )
    )


def _standing(
    maximums: list[Maximum], starting_price: int, number: int | None, status: str
) -> Literal["leading", "outbid", "won", "lost"] | None:
    """Whether a bidder leads a live auction, or won a sold one."""
    if status not in ("live", "sold") or number is None or not maximums:
        return None
    is_leading = standing(maximums, starting_price).leader == number
    if status == "sold":
        return "won" if is_leading else "lost"
    return "leading" if is_leading else "outbid"
