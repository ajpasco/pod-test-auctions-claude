"""Giving a newly published listing its auction."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import opening
from app.auctions.clock import db_now
from app.auctions.errors import ListingHasGaps
from app.db.models import Auction, AuctionBidder, Listing


async def schedule(db: AsyncSession, listing: Listing) -> Auction:
    """Makes the listing's auction. With no set start it opens at once. The caller has locked the
    listing's row, and commits."""
    if listing.length_days is None or listing.starting_price_cents is None:
        raise ListingHasGaps
    starts_at = listing.starts_at or await db_now(db)
    auction = Auction(
        listing_id=listing.id,
        status="scheduled",
        starts_at=starts_at,
        ends_at=starts_at + timedelta(days=listing.length_days),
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
    if listing.starts_at is None:
        await opening.open(db, auction.id)
    return auction
