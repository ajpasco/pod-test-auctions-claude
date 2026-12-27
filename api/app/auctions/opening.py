"""Opening an auction at its start."""

import asyncio
import json

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

# A module, not its names: bidding imports this module too.
from app.auctions import bidding
from app.auctions.clock import db_now, in_ms
from app.db.models import Auction
from app.log import entries

# The seller's bidder number in their own auction. Bidders count from 1.
SELLER = 0


async def open(db: AsyncSession, auction_id: int) -> None:
    """Makes a scheduled auction live and writes the first entry of its log. Does nothing before its
    start, once it is open, or while another worker has it. The caller commits."""
    now = await db_now(db)
    auction = await db.scalar(
        select(Auction)
        .where(
            Auction.id == auction_id,
            Auction.status == "scheduled",
            Auction.starts_at <= now,
        )
        .with_for_update(skip_locked=True)
    )
    if auction is None:
        return
    # Opened late, it still runs for its whole length.
    auction.ends_at = now + (auction.ends_at - auction.starts_at)
    auction.starts_at = now
    auction.status = "live"
    await entries.add(
        db,
        auction.id,
        "opened",
        {
            "start": auction.current_price_cents,
            "starts": in_ms(auction.starts_at),
            "ends": in_ms(auction.ends_at),
            "seller": SELLER,
        },
    )
    # PostgreSQL sends it when the transaction commits, so open pages show it Live (BUG-128).
    notice = json.dumps({"auction_id": auction.id})
    await db.execute(select(func.pg_notify(bidding.CHANNEL, notice)))


async def open_due(sessions: async_sessionmaker[AsyncSession]) -> None:
    """Opens each scheduled auction whose start has passed, each in its own transaction. The worker
    calls this every 250 ms. One failure stops no other."""
    async with sessions() as db:
        due = await db.scalars(
            select(Auction.id).where(
                Auction.status == "scheduled", Auction.starts_at <= await db_now(db)
            )
        )

    async def open_one(auction_id: int) -> None:
        async with sessions.begin() as db:
            await open(db, auction_id)

    results = await asyncio.gather(*map(open_one, due), return_exceptions=True)
    if errors := [result for result in results if isinstance(result, Exception)]:
        raise ExceptionGroup("some auctions did not open", errors)
