"""The catalog of live lots, as everyone sees it (REQ-6 AC4, AC6)."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.models import Auction, Listing, ListingPhoto
from app.listings.photos import Copies, shown

PAGE_SIZE = 24


@dataclass(frozen=True)
class Card:
    auction_id: int
    lot_number: int | None
    title: str | None
    status: str
    photo: Copies | None
    price_cents: int
    bid_count: int
    starts_at: datetime
    ends_at: datetime
    # Nobody can watch a lot until STR-38.
    is_watched: bool = False


@dataclass(frozen=True)
class CatalogPage:
    page: int
    pages: int
    total: int
    now: datetime
    lots: list[Card]


async def live(db: AsyncSession, page: int) -> CatalogPage:
    """One page of the live lots, ending soonest first. A page past the end is the last one."""
    now = await db_now(db)
    # One past its end is over, even before the worker has closed it.
    is_live = (Auction.status == "live", Auction.ends_at > now)
    total = (
        await db.scalar(select(func.count()).select_from(Auction).where(*is_live)) or 0
    )
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(page, pages)

    first_photo = (
        select(ListingPhoto.id)
        .where(ListingPhoto.listing_id == Auction.listing_id)
        .order_by(ListingPhoto.position)
        .limit(1)
        .correlate(Auction)
        .scalar_subquery()
    )
    rows = await db.execute(
        select(Auction, Listing, ListingPhoto)
        .join(Listing, Listing.id == Auction.listing_id)
        .join(ListingPhoto, ListingPhoto.id == first_photo)
        .where(*is_live)
        .order_by(Auction.ends_at, Auction.id)
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    )
    cards = [
        Card(
            auction_id=auction.id,
            lot_number=listing.lot_number,
            title=listing.title,
            status=auction.status,
            photo=shown(photo).copies,
            price_cents=auction.current_price_cents,
            bid_count=auction.bid_count,
            starts_at=auction.starts_at,
            ends_at=auction.ends_at,
        )
        for auction, listing, photo in rows
    ]
    return CatalogPage(page, pages, total, now, cards)
