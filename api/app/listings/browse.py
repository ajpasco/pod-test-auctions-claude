"""The catalog, as everyone sees it: one view, searched, filtered and sorted (REQ-6 AC1 to AC4,
AC6)."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.models import Auction, Listing, ListingPhoto
from app.listings.photos import READY, Copies, shown
from app.listings.search import matches

PAGE_SIZE = 24
# What Ending soon looks ahead to.
SOON = timedelta(hours=1)

Show = Literal["live", "ending_soon", "scheduled", "closed"]
Sort = Literal["ending_soon", "newest", "most_bids", "lowest_price", "highest_price"]

# Each order ends with the auction's ID, so lots that tie keep one order on every load.
_ORDERS = {
    "ending_soon": (Auction.ends_at, Auction.id),
    "newest": (Auction.starts_at.desc(), Auction.id),
    "most_bids": (Auction.bid_count.desc(), Auction.id),
    "lowest_price": (Auction.current_price_cents, Auction.id),
    "highest_price": (Auction.current_price_cents.desc(), Auction.id),
}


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
class View:
    """What is being browsed. Prices are in cents, and either bound may be left open. A search of
    only spaces is no search."""

    show: Show = "live"
    sort: Sort = "ending_soon"
    category: str | None = None
    lowest_price_cents: int | None = None
    highest_price_cents: int | None = None
    search: str = ""
    page: int = 1


@dataclass(frozen=True)
class CatalogPage:
    page: int
    pages: int
    total: int
    now: datetime
    lots: list[Card]


def _shown(view: View, now: datetime) -> list[ColumnElement[bool]]:
    """Which auctions the view holds. One past its end is over, even before the worker has
    closed it."""
    conditions: list[ColumnElement[bool]]
    if view.show == "scheduled":
        conditions = [Auction.status == "scheduled"]
    elif view.show == "closed":
        conditions = [Auction.status.in_(("sold", "unsold", "cancelled"))]
    else:
        conditions = [Auction.status == "live", Auction.ends_at > now]
    if view.show == "ending_soon":
        conditions.append(Auction.ends_at <= now + SOON)
    if view.category is not None:
        conditions.append(Listing.category == view.category)
    if view.lowest_price_cents is not None:
        conditions.append(Auction.current_price_cents >= view.lowest_price_cents)
    if view.highest_price_cents is not None:
        conditions.append(Auction.current_price_cents <= view.highest_price_cents)
    if (searched := matches(view.search)) is not None:
        conditions.append(searched)
    return conditions


async def catalog(db: AsyncSession, view: View) -> CatalogPage:
    """One page of the view. A page past the end is the last one."""
    now = await db_now(db)
    where = _shown(view, now)
    total = (
        await db.scalar(
            select(func.count())
            .select_from(Auction)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(*where)
        )
        or 0
    )
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(view.page, pages)

    first_photo = (
        select(ListingPhoto.id)
        # A photo added since the listing was published can still be checking (BUG-93).
        .where(ListingPhoto.listing_id == Auction.listing_id, READY)
        .order_by(ListingPhoto.position)
        .limit(1)
        .correlate(Auction)
        .scalar_subquery()
    )
    rows = await db.execute(
        select(Auction, Listing, ListingPhoto)
        .join(Listing, Listing.id == Auction.listing_id)
        .join(ListingPhoto, ListingPhoto.id == first_photo)
        .where(*where)
        .order_by(*_ORDERS[view.sort])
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
