"""Late bids extend the auction (REQ-4 AC1)."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import Integer, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import in_ms
from app.db.models import Auction, LogEntry
from app.log import entries

WINDOW = timedelta(minutes=2)
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def new_end(now: datetime, ends_at: datetime) -> datetime | None:
    """The end after a bid accepted at `now`, or None when the bid leaves it alone. With exactly
    two minutes left the new end would equal the old one, so nothing changes."""
    later = now + WINDOW
    return later if later > ends_at else None


async def extend(db: AsyncSession, auction: Auction, now: datetime) -> bool:
    """Moves the end for the auction's latest bid, accepted at `now`, and logs it after the bid's
    own entry. The caller holds the auction's lock and commits."""
    moved = new_end(now, auction.ends_at)
    if moved is None:
        return False
    auction.ends_at = moved
    await db.flush()
    await entries.add(
        db, auction.id, "extended", {"bid": auction.bid_count, "ends": in_ms(moved)}
    )
    return True


async def as_of_bid(
    db: AsyncSession, auction: Auction, bid_sequence: int
) -> tuple[datetime, bool]:
    """The end just after a bid, and whether that bid moved it, read back from the log, so that a
    retry gives the first receipt again (BUG-85)."""
    bid_of_entry = LogEntry.data["bid"].astext.cast(Integer)
    last = (
        await db.execute(
            select(LogEntry.kind, LogEntry.data)
            .where(
                LogEntry.auction_id == auction.id,
                or_(
                    LogEntry.kind == "opened",
                    (LogEntry.kind == "extended") & (bid_of_entry <= bid_sequence),
                ),
            )
            .order_by(LogEntry.sequence.desc())
            .limit(1)
        )
    ).one_or_none()
    if last is None:
        # Made without an opened entry, as the load test's lots are.
        return auction.ends_at, False
    ends = _EPOCH + timedelta(milliseconds=last.data["ends"])
    return ends, last.kind == "extended" and last.data["bid"] == bid_sequence
