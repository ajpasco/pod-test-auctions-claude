"""An auction's public log as everyone reads it, and the whole of it as **Save log** downloads it
(REQ-10 AC2, AC3, AC5 and AC13). Entries are given as stored: they name bidder numbers only, and
while the auction is live or cancelled none holds a maximum or a salt. Those arrive only in the
reveal entry at the close, and the file then also gives the result the app records. The file also
carries what the founder's sample carries (REQ-20): the starting price and the price shown, the lot
on every entry and the receipt code on every bid."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.models import Auction, Bid, Listing, LogEntry, PublishedFingerprint
from app.log.errors import LogNotFound
from app.log.fingerprints import receipt_code
from app.settings import Settings, get_settings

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
class SavedEntry(Entry):
    lot: int
    # A bid's receipt code, worked out here: it is neither stored nor hashed. None for other kinds.
    code: str | None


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
    # The lot's starting price, in every status.
    start: int
    winner: int | None
    # The price the lot shows: the current price while live, the final price once sold.
    price: int | None
    public_copy_url: str | None
    entries: list[SavedEntry]


async def read_page(
    db: AsyncSession, auction_id: int, before: int | None, only_bids: bool = False
) -> Page:
    """The newest entries, or the newest before `before`. With `only_bids`, the lot's bid history
    (REQ-24 AC1): bids alone, and on the first page of a closed lot also the reveal entry, newer
    than every bid, which gives their maximums. A live lot has no reveal, so nothing in its answer
    holds a maximum or a salt. Raises LogNotFound."""
    auction, listing = await _auction(db, auction_id)
    query = select(LogEntry).where(LogEntry.auction_id == auction_id)
    if only_bids:
        query = query.where(LogEntry.kind == "bid")
    if before is not None:
        query = query.where(LogEntry.sequence < before)
    rows = list(
        await db.scalars(query.order_by(LogEntry.sequence.desc()).limit(PAGE + 1))
    )
    shown = rows[:PAGE]
    reveal = (
        await db.scalar(
            select(LogEntry).where(
                LogEntry.auction_id == auction_id, LogEntry.kind == "revealed"
            )
        )
        if only_bids and before is None
        else None
    )
    return Page(
        auction_id=auction.id,
        lot_number=_number(listing),
        title=listing.title or "",
        status=auction.status,
        bid_count=auction.bid_count,
        entries=[_entry(row) for row in ([reveal] if reveal else []) + shown],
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
    sold = auction.status == "sold"
    lot = _number(listing)
    return SavedLog(
        lot=lot,
        title=listing.title or "",
        status=auction.status,
        # To the second: the file needs no finer time, and a fraction of a second like .650000 reads
        # like an amount in cents.
        saved_at=(await db_now(db)).replace(microsecond=0),
        # The result as the app records and shows it, as the lot page reads it, for the checks to
        # compare with what the log gives.
        winner=await db.scalar(
            select(Bid.bidder_number).where(Bid.id == auction.leading_bid_id)
        )
        if sold
        else None,
        start=_start(auction, listing),
        price=auction.current_price_cents if sold or auction.status == "live" else None,
        public_copy_url=copy_url(get_settings(), lot)
        if await db.get(PublishedFingerprint, auction_id)
        else None,
        entries=[_saved(row, lot) for row in rows],
    )


def copy_path(lot: int) -> str:
    """Where a lot's copy lives in the public repository. A lot number is never used twice."""
    return f"lots/{lot}.json"


def copy_url(settings: Settings, lot: int) -> str:
    """The copy's address, which anyone can open. It is the same before and after the copy exists,
    so the copy can carry it too, as Save log's file does."""
    site = "https://github.com"
    if settings.local_services_url:
        site = f"{settings.local_services_url}/github"
    return f"{site}/{settings.fingerprint_repo}/blob/HEAD/{copy_path(lot)}"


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


def _start(auction: Auction, listing: Listing) -> int:
    # A published listing always has its starting price. Until the first bid, so does the auction.
    if listing.starting_price_cents is not None:
        return listing.starting_price_cents
    return auction.current_price_cents


def _saved(row: LogEntry, lot: int) -> SavedEntry:
    bid = row.data.get("bid")
    return SavedEntry(
        seq=row.sequence,
        kind=row.kind,
        data=row.data,
        previous=row.previous_fingerprint,
        hash=row.fingerprint,
        lot=lot,
        code=receipt_code(bid, row.fingerprint)
        if row.kind == "bid" and isinstance(bid, int)
        else None,
    )


def _entry(row: LogEntry) -> Entry:
    return Entry(
        seq=row.sequence,
        kind=row.kind,
        data=row.data,
        previous=row.previous_fingerprint,
        hash=row.fingerprint,
    )
