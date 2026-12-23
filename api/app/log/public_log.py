"""An auction's public log as everyone reads it, and the whole of it as **Save log** downloads it
(REQ-10 AC2, AC3, AC5 and AC13). Entries are given as stored: they name bidder numbers only, and
while the auction is live or cancelled none holds a maximum or a salt. Those arrive only in the
reveal entry at the close, and the file then also gives the result its closed entry records."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.models import Auction, Listing, LogEntry
from app.log.errors import LogNotFound

# Entries on one page of the log.
PAGE = 4


@dataclass(frozen=True)
class Entry:
    seq: int
    kind: str
    data: dict[str, object]
    previous: str
    hash: str


@dataclass(frozen=True)
class Page:
    auction_id: int
    lot_number: int
    title: str
    status: str
    bid_count: int
    entries: list[Entry]
    earlier_than: int | None


@dataclass(frozen=True)
class SavedLog:
    lot: int
    title: str
    status: str
    saved_at: datetime
    winner: int | None
    price: int | None
    public_copy_url: str | None
    entries: list[Entry]


async def read_page(db: AsyncSession, auction_id: int, before: int | None) -> Page:
    """The newest entries, or the newest before `before`. Raises LogNotFound."""
    auction, listing = await _auction(db, auction_id)
    query = select(LogEntry).where(LogEntry.auction_id == auction_id)
    if before is not None:
        query = query.where(LogEntry.sequence < before)
    rows = list(
        await db.scalars(query.order_by(LogEntry.sequence.desc()).limit(PAGE + 1))
    )
    shown = rows[:PAGE]
    return Page(
        auction_id=auction.id,
        lot_number=_number(listing),
        title=listing.title or "",
        status=auction.status,
        bid_count=auction.bid_count,
        entries=[_entry(row) for row in shown],
        earlier_than=shown[-1].sequence if len(rows) > PAGE else None,
    )


async def read_whole(db: AsyncSession, auction_id: int) -> SavedLog:
    """Every entry, oldest first. Raises LogNotFound."""
    auction, listing = await _auction(db, auction_id)
    rows = list(
        await db.scalars(
            select(LogEntry)
            .where(LogEntry.auction_id == auction_id)
            .order_by(LogEntry.sequence)
        )
    )
    closed = rows[-1].data if rows and rows[-1].kind == "closed" else {}
    return SavedLog(
        lot=_number(listing),
        title=listing.title or "",
        status=auction.status,
        # To the second: the file needs no finer time, and a fraction of a second like .650000 reads
        # like an amount in cents.
        saved_at=(await db_now(db)).replace(microsecond=0),
        # The result as the closed entry records it, for the checks to compare. STR-37 publishes
        # the copy.
        winner=_whole(closed.get("winner")),
        price=_whole(closed.get("price")),
        public_copy_url=None,
        entries=[_entry(row) for row in rows],
    )


async def _auction(db: AsyncSession, auction_id: int) -> tuple[Auction, Listing]:
    found = (
        await db.execute(
            select(Auction, Listing)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Auction.id == auction_id, Listing.status == "published")
        )
    ).one_or_none()
    if found is None:
        raise LogNotFound
    auction, listing = found
    return auction, listing


def _number(listing: Listing) -> int:
    if listing.lot_number is None:
        raise LogNotFound
    return listing.lot_number


def _whole(value: object) -> int | None:
    return value if isinstance(value, int) else None


def _entry(row: LogEntry) -> Entry:
    return Entry(
        seq=row.sequence,
        kind=row.kind,
        data=row.data,
        previous=row.previous_fingerprint,
        hash=row.fingerprint,
    )
