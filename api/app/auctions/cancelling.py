"""Cancelling an auction for good: by its seller before the first bid (REQ-2 AC2, AC7), or by an
admin's removal with a reason (STR-48, REQ-11 AC4)."""

import json

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.bidding import CHANNEL
from app.auctions.clock import db_now, in_ms
from app.auctions.errors import AuctionEnded, AuctionNotFound, ListingHasBid
from app.db.models import Auction, Listing
from app.listings.errors import ListingNotFound
from app.log import entries


async def cancel(
    db: AsyncSession, auction_id: int, *, reason: str | None = None
) -> bool:
    """Cancels a scheduled or live auction and ends its log with a cancelled entry, so that it never
    opens, takes no bid and has no result. With no reason it is the seller's, refused with
    ListingHasBid after the first bid; with one it is an admin's removal, bids or not. The public
    entry says only who, never the reason, which goes in the admin log (REQ-11 AC4, D-22). Raises
    AuctionEnded once it has closed or its end has passed. Once cancelled, it does nothing and
    gives False. The caller commits."""
    auction = await db.scalar(
        select(Auction)
        .where(Auction.id == auction_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if auction is None:
        raise AuctionNotFound
    if auction.status == "cancelled":
        return False
    # Read after the wait for the lock, which a bid can hold.
    now = await db_now(db)
    if reason is None and auction.bid_count > 0:
        raise ListingHasBid
    if auction.status not in ("scheduled", "live") or now >= auction.ends_at:
        raise AuctionEnded
    auction.status = "cancelled"
    auction.closed_at = now
    await db.flush()
    by = "seller" if reason is None else "admin"
    await entries.add(db, auction.id, "cancelled", {"time": in_ms(now), "by": by})
    # PostgreSQL sends it when the transaction commits, and never if it does not.
    notice = json.dumps({"auction_id": auction.id})
    await db.execute(select(func.pg_notify(CHANNEL, notice)))
    return True


async def cancel_own(db: AsyncSession, seller_id: int, listing_id: int) -> None:
    """The seller cancels their own published listing, and it commits. Raises ListingNotFound for
    a draft or another's, and refuses as `cancel` does."""
    auction_id = await db.scalar(
        select(Auction.id)
        .join(Listing, Listing.id == Auction.listing_id)
        .where(
            Listing.id == listing_id,
            Listing.seller_id == seller_id,
            Listing.status == "published",
        )
    )
    if auction_id is None:
        raise ListingNotFound
    await cancel(db, auction_id)
    await db.commit()
