"""Adds entries to an auction's public log. Only the functions in `app/auctions/` that lock the
auction's row call this."""

from typing import Any, Literal, get_args

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Listing, LogEntry
from app.log.errors import LockNotHeld, UnknownKind
from app.log.fingerprints import FIRST_PREVIOUS, body, fingerprint

Kind = Literal["opened", "bid", "extended", "revealed", "closed", "cancelled"]

# A row's xmin is the transaction, or the savepoint, that wrote it, and xmax marks who locked it.
# If the writer is still in progress it is this transaction, because no other could see the row yet.
_ROW = text(
    "SELECT xmax, pg_xact_status("
    "(pg_current_xact_id()::text::bigint - age(xmin))::text::xid8"
    ") = 'in progress' AS written_here"
    " FROM auctions WHERE id = :auction_id"
)
_TRY_LOCK = text(
    "SELECT id FROM auctions WHERE id = :auction_id FOR UPDATE SKIP LOCKED"
)
_LOCK_MARK = text("SELECT xmax FROM auctions WHERE id = :auction_id")


async def _lock_held(db: AsyncSession, auction_id: int) -> bool:
    """Whether this transaction has written the auction's row or locked it with
    `with_for_update()`. Both keep every other writer out; weaker locks do not.

    PostgreSQL does not say how strong a lock is. So this takes the full lock again inside a
    savepoint: that leaves the row's mark alone only when the transaction already had it."""
    auction = {"auction_id": auction_id}
    row = (await db.execute(_ROW, auction)).one_or_none()
    if row is None:
        return False
    if row.written_here:
        return True
    connection = await db.connection()
    async with connection.begin_nested() as savepoint:
        locked = await connection.scalar(_TRY_LOCK, auction)
        mark = await connection.scalar(_LOCK_MARK, auction)
        await savepoint.rollback()
    return locked is not None and mark == row.xmax


async def add(
    db: AsyncSession, auction_id: int, kind: Kind, data: dict[str, Any]
) -> LogEntry:
    """Adds the auction's next entry. First lock its row with `with_for_update()`, in the same
    transaction. The caller commits."""
    if kind not in get_args(Kind):
        raise UnknownKind
    if not await _lock_held(db, auction_id):
        raise LockNotHeld
    last = (
        await db.execute(
            select(LogEntry.sequence, LogEntry.fingerprint)
            .where(LogEntry.auction_id == auction_id)
            .order_by(LogEntry.sequence.desc())
            .limit(1)
        )
    ).one_or_none()
    sequence, previous = (
        (last.sequence + 1, last.fingerprint) if last else (1, FIRST_PREVIOUS)
    )
    # Every entry names its lot (REQ-19 AC2). Publishing gives the number before the auction's
    # first entry, so only a draft, whose log is never public, has none.
    lot = await db.scalar(
        select(Listing.lot_number)
        .join(Auction, Auction.listing_id == Listing.id)
        .where(Auction.id == auction_id)
    )
    entry = LogEntry(
        auction_id=auction_id,
        sequence=sequence,
        kind=kind,
        data=data,
        previous_fingerprint=previous,
        fingerprint=fingerprint(
            previous, body(lot=lot, seq=sequence, kind=kind, data=data)
        ),
    )
    db.add(entry)
    await db.flush()
    return entry
