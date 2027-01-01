"""The lots a person watches (REQ-7 AC1). Each person reads and changes only their own."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, exists, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.models import Auction, Watch
from app.jobs import Job
from app.listings.browse import CLOSED, PAGE_SIZE, Card, cards
from app.listings.errors import LotNotFound
from app.notify import due


@dataclass(frozen=True)
class Watchlist:
    # The database's clock, which countdowns follow.
    now: datetime
    lots: list[Card]
    # The page asked for, or None when every lot was asked for at once (REQ-21 AC3).
    page: int | None
    pages: int
    total: int


async def watch(db: AsyncSession, user_id: int, auction_id: int) -> Job | None:
    """Watches any auction, whatever its status. Asking twice is the same as once. A lot in its last
    hour gets its ending-soon email at once: gives its send, to start now that this has committed.
    Raises LotNotFound."""
    if await db.get(Auction, auction_id) is None:
        raise LotNotFound
    await db.execute(
        insert(Watch)
        .values(user_id=user_id, auction_id=auction_id)
        .on_conflict_do_nothing()
    )
    job = await due.ending_soon(db, user_id, auction_id)
    await db.commit()
    return job


async def stop(db: AsyncSession, user_id: int, auction_id: int) -> None:
    """Stops watching. One not watched is left as it is."""
    await db.execute(
        delete(Watch).where(Watch.user_id == user_id, Watch.auction_id == auction_id)
    )
    await db.commit()


async def watched(db: AsyncSession, user_id: int, page: int | None = None) -> Watchlist:
    """The lots this person watches, 24 a page, or every one when `page` is None: the open ones
    first, ending soonest, then the closed and cancelled ones with their status. A page past the
    last is empty."""
    mine = exists().where(Watch.user_id == user_id, Watch.auction_id == Auction.id)
    order = (Auction.status.in_(CLOSED), Auction.ends_at, Auction.id)
    now = await db_now(db)
    if page is None:
        lots = await cards(db, [mine], order, user_id)
        return Watchlist(now, lots, None, 1, len(lots))
    total = await db.scalar(select(func.count()).select_from(Auction).where(mine)) or 0
    lots = await cards(
        db, [mine], order, user_id, limit=PAGE_SIZE, offset=(page - 1) * PAGE_SIZE
    )
    return Watchlist(now, lots, page, max(1, -(-total // PAGE_SIZE)), total)
