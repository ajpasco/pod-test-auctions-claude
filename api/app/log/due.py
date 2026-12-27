"""What is due in the bid logs. The minute sweep calls `due`."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Listing, PublishedFingerprint
from app.jobs import Job
from app.log import publishing


async def due(db: AsyncSession) -> list[Job]:
    """A publication for each closed auction with no public copy, in case the one the close queued
    was lost (REQ-10 AC7)."""
    waiting = await db.scalars(
        select(Auction.id)
        .join(Listing, Listing.id == Auction.listing_id)
        .outerjoin(PublishedFingerprint, PublishedFingerprint.auction_id == Auction.id)
        .where(
            Auction.status.in_(publishing.CLOSED),
            Listing.status == "published",
            PublishedFingerprint.auction_id.is_(None),
        )
        .order_by(Auction.id)
    )
    return [publishing.job(auction_id) for auction_id in waiting]
