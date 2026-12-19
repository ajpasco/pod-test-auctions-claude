"""Adds entries to an auction's public log. Only the functions in `app/auctions/` that lock the
auction's row call this."""

from typing import Any, Literal, get_args

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import LogEntry
from app.log.errors import LockNotHeld, UnknownKind
from app.log.fingerprints import FIRST_PREVIOUS, fingerprint

Kind = Literal["opened", "bid", "extended", "revealed", "closed", "cancelled"]

# PostgreSQL marks a row with the transaction that wrote it (xmin) and the one that locked it
# (xmax). A lock taken inside a savepoint has another number, so it is refused. Adding a row that
# points to the auction, such as a new bidder's, also marks it, with a weaker lock this check cannot
# tell apart. If two writers ever got past it, the table's primary key would refuse the second.
_LOCK_HELD = text(
    "SELECT pg_current_xact_id_if_assigned()::xid IN (xmin, xmax)"
    " FROM auctions WHERE id = :auction_id"
)


async def add(
    db: AsyncSession, auction_id: int, kind: Kind, data: dict[str, Any]
) -> LogEntry:
    """Adds the auction's next entry. First lock its row with `with_for_update()`, in the same
    transaction and outside any savepoint. The caller commits."""
    if kind not in get_args(Kind):
        raise UnknownKind
    if not await db.scalar(_LOCK_HELD, {"auction_id": auction_id}):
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
    entry = LogEntry(
        auction_id=auction_id,
        sequence=sequence,
        kind=kind,
        data=data,
        previous_fingerprint=previous,
        fingerprint=fingerprint(seq=sequence, kind=kind, data=data, previous=previous),
    )
    db.add(entry)
    await db.flush()
    return entry
