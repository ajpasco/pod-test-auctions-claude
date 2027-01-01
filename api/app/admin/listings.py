"""Finding a listing, and removing one with a reason (REQ-11 AC1, AC4, AC5; JRN-7)."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, RowMapping, Select, case, func, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import actions
from app.admin.errors import ListingNotFound
from app.auctions import cancelling
from app.auctions.opening import SELLER
from app.db.models import Auction, AuctionBidder, Listing, User
from app.jobs import Job
from app.listings import photos
from app.notify import queue

PAGE_SIZE = 24
# The email both the seller and the bidders get (docs/mockup.html#m-removed, #m-removed-seller).
EMAIL = "listing_removed"
# Lot numbers are 32-bit, so a longer number cannot be one.
_LARGEST_LOT_NUMBER = 2**31 - 1


@dataclass(frozen=True)
class Row:
    id: int
    lot_number: int
    title: str
    status: str
    price_cents: int
    bid_count: int
    seller_name: str
    ends_at: datetime
    photo: photos.Copies | None


@dataclass(frozen=True)
class Found:
    page: int
    pages: int
    listings: list[Row]


async def find(db: AsyncSession, search: str, page: int) -> Found:
    """Published listings whose title holds the search, in any case, or whose lot number it is,
    newest first. No search lists them all. A page past the end is the last one."""
    matches = _matching(search)
    total = await db.scalar(
        select(func.count())
        .select_from(Listing)
        .join(Auction, Auction.listing_id == Listing.id)
        .where(Listing.status == "published", matches)
    )
    pages = max(1, -(-(total or 0) // PAGE_SIZE))
    page = min(page, pages)
    rows = await db.execute(
        _rows()
        .where(Listing.status == "published", matches)
        .order_by(Listing.published_at.desc(), Listing.id.desc())
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    )
    return Found(page, pages, await _with_photos(db, list(rows.mappings())))


async def remove(
    db: AsyncSession, admin_id: int, listing_id: int, reason: str
) -> tuple[Row, list[Job]]:
    """Cancels the listing's auction, records the reason in the admin log only, and asks for one
    email to the seller and to each bidder. It commits. Removing it again changes nothing. Raises
    ListingNotFound for a draft or an unknown ID, and AuctionEnded once the auction has ended."""
    found = (
        await db.execute(
            select(Auction.id, Listing.seller_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.id == listing_id, Listing.status == "published")
        )
    ).one_or_none()
    if found is None:
        raise ListingNotFound
    auction_id, seller_id = found
    jobs: list[Job] = []
    if await cancelling.cancel(db, auction_id, reason=reason):
        await actions.record(
            db, admin_id, "remove_listing", listing_id=listing_id, reason=reason
        )
        bidders = await db.scalars(
            select(AuctionBidder.user_id)
            .where(
                AuctionBidder.auction_id == auction_id,
                AuctionBidder.bidder_number != SELLER,
                AuctionBidder.user_id.is_not(None),
            )
            .order_by(AuctionBidder.bidder_number)
        )
        for user_id in (seller_id, *bidders):
            jobs.append(await queue.add(db, EMAIL, auction_id, user_id=user_id))
    await db.commit()
    row = (await db.execute(_rows().where(Listing.id == listing_id))).mappings().one()
    (shown,) = await _with_photos(db, [row])
    return shown, jobs


async def _with_photos(db: AsyncSession, rows: Sequence[RowMapping]) -> list[Row]:
    """The rows, each with its listing's first ready photo, read in one query."""
    first = await photos.first_of(db, [row["id"] for row in rows])
    return [Row(**row, photo=first.get(row["id"])) for row in rows]


def _rows() -> Select[*tuple[Any, ...]]:
    return (
        select(
            Listing.id,
            Listing.lot_number,
            Listing.title,
            Auction.status,
            Auction.current_price_cents.label("price_cents"),
            Auction.bid_count,
            case(
                (User.deleted_at.is_(None), User.display_name),
                else_="Deleted user",
            ).label("seller_name"),
            Auction.ends_at,
        )
        .join(Auction, Auction.listing_id == Listing.id)
        .join(User, User.id == Listing.seller_id)
    )


def _matching(search: str) -> ColumnElement[bool]:
    text = search.strip()
    if not text:
        return true()
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    title = Listing.title.ilike(f"%{escaped}%", escape="\\")
    if text.isascii() and text.isdigit() and int(text) <= _LARGEST_LOT_NUMBER:
        return or_(title, Listing.lot_number == int(text))
    return title
