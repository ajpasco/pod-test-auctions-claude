"""Giving a published listing its auction, and moving it while it is still scheduled."""

import json
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import bidding, opening
from app.auctions.clock import db_now
from app.auctions.errors import (
    AuctionEnded,
    AuctionNotFound,
    ListingHasBid,
    ListingHasGaps,
)
from app.db.models import Auction, AuctionBidder, Listing


async def schedule(
    db: AsyncSession, listing: Listing, auction: Auction | None = None
) -> Auction:
    """Makes the listing's auction. With no set start it opens at once. Given the listing's auction
    from `hold`, with its terms not locked, sets it to the listing's price, start and length
    instead, and tells open pages at the commit. The caller has locked the listing's row, and
    commits."""
    if listing.length_days is None or listing.starting_price_cents is None:
        raise ListingHasGaps
    starts_at = listing.starts_at or await db_now(db)
    ends_at = starts_at + timedelta(days=listing.length_days)
    if auction is None:
        auction = Auction(
            listing_id=listing.id,
            status="scheduled",
            starts_at=starts_at,
            ends_at=ends_at,
            current_price_cents=listing.starting_price_cents,
        )
        db.add(auction)
        await db.flush()
        db.add(
            AuctionBidder(
                auction_id=auction.id,
                bidder_number=opening.SELLER,
                user_id=listing.seller_id,
            )
        )
    else:
        auction.starts_at = starts_at
        auction.ends_at = ends_at
        auction.current_price_cents = listing.starting_price_cents
        await db.flush()
        # PostgreSQL sends it when the transaction commits, so open pages show the new terms
        # (BUG-128). Opening at once sends the same one, which PostgreSQL sends only once.
        notice = json.dumps({"auction_id": auction.id})
        await db.execute(select(func.pg_notify(bidding.CHANNEL, notice)))
    if listing.starts_at is None:
        await opening.open(db, auction.id)
    return auction


def terms_locked(auction: Auction, now: datetime) -> bool:
    """Whether the price, start and length are fixed: once the auction is due to open, because its
    log's first entry records them (REQ-2 AC2)."""
    return auction.status != "scheduled" or auction.starts_at <= now


async def hold(db: AsyncSession, listing_id: int) -> tuple[Auction, bool]:
    """A published listing's auction, locked until the caller commits so that no bid comes in while
    the listing changes, and whether its terms are locked. Raises ListingHasBid after the first bid,
    and AuctionEnded once it is over."""
    auction = await db.scalar(
        select(Auction)
        .where(Auction.listing_id == listing_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if auction is None:
        raise AuctionNotFound
    # Read after the wait for the lock, which can outlast the auction.
    now = await db_now(db)
    if auction.bid_count > 0:
        raise ListingHasBid
    if auction.status not in ("scheduled", "live") or now >= auction.ends_at:
        raise AuctionEnded
    return auction, terms_locked(auction, now)
