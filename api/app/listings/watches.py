"""The lots a person watches (REQ-7 AC1). Each person reads and changes only their own."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, exists
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now
from app.db.models import Auction, Watch
from app.listings.browse import CLOSED, Card, cards
from app.listings.errors import LotNotFound


@dataclass(frozen=True)
class Watchlist:
    # The database's clock, which countdowns follow.
    now: datetime
    lots: list[Card]


async def watch(db: AsyncSession, user_id: int, auction_id: int) -> None:
    """Watches any auction, whatever its status. Asking twice is the same as once. Raises
    LotNotFound."""
    if await db.get(Auction, auction_id) is None:
        raise LotNotFound
    await db.execute(
        insert(Watch)
        .values(user_id=user_id, auction_id=auction_id)
        .on_conflict_do_nothing()
    )
    await db.commit()


async def stop(db: AsyncSession, user_id: int, auction_id: int) -> None:
    """Stops watching. One not watched is left as it is."""
    await db.execute(
        delete(Watch).where(Watch.user_id == user_id, Watch.auction_id == auction_id)
    )
    await db.commit()


async def watched(db: AsyncSession, user_id: int) -> Watchlist:
    """Every lot this person watches: the open ones first, ending soonest, then the closed and
    cancelled ones with their status."""
    mine = exists().where(Watch.user_id == user_id, Watch.auction_id == Auction.id)
    order = (Auction.status.in_(CLOSED), Auction.ends_at, Auction.id)
    return Watchlist(await db_now(db), await cards(db, [mine], order, user_id))
