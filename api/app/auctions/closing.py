"""Closing an auction at its end (REQ-4 AC4, AC5), and its emails (REQ-7 AC2)."""

import asyncio
import json

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auctions.bidding import CHANNEL, highest_maximums
from app.auctions.clock import db_now, in_ms
from app.auctions.errors import ListingHasGaps, WinnerHasNoAccount
from app.auctions.opening import SELLER
from app.auctions.price import standing
from app.db.models import Auction, AuctionBidder, Listing
from app.log import entries, reveals
from app.notify import queue
from app.payments import opening_orders


async def close(db: AsyncSession, auction_id: int) -> None:
    """Closes a live auction whose end has passed: the highest maximum wins at the price the rules
    give, the log reveals every maximum and then records the close, and a sale gets its order.
    The winner, every other bidder and the seller each get one email's row, which the sweep sends.
    Does nothing before the end, once it is closed or cancelled, or while a bid or another worker
    holds it. The caller commits, so all of it is saved or none."""
    # Read before the lock, which is never waited for: a bid holding it is before the end.
    now = await db_now(db)
    auction = await db.scalar(
        select(Auction)
        .where(
            Auction.id == auction_id,
            Auction.status == "live",
            Auction.ends_at <= now,
        )
        .with_for_update(skip_locked=True)
        .execution_options(populate_existing=True)
    )
    if auction is None:
        return
    listing = await db.scalar(select(Listing).where(Listing.id == auction.listing_id))
    if listing is None or listing.starting_price_cents is None:
        raise ListingHasGaps
    maximums = await highest_maximums(db, auction.id, auction.bid_count)
    auction.closed_at = now
    if not maximums:
        auction.status = "unsold"
        await db.flush()
        await entries.add(
            db,
            auction.id,
            "closed",
            {"time": in_ms(now), "winner": None, "price": None},
        )
        await queue.add(db, "unsold", auction.id, user_id=listing.seller_id)
    else:
        winner = standing(maximums, listing.starting_price_cents)
        auction.status = "sold"
        auction.current_price_cents = winner.price_cents
        await db.flush()
        await reveals.reveal(db, auction.id, now)
        await entries.add(
            db,
            auction.id,
            "closed",
            {"time": in_ms(now), "winner": winner.leader, "price": winner.price_cents},
        )
        buyer_id = await db.scalar(
            select(AuctionBidder.user_id).where(
                AuctionBidder.auction_id == auction.id,
                AuctionBidder.bidder_number == winner.leader,
            )
        )
        if buyer_id is None:
            raise WinnerHasNoAccount
        await opening_orders.open_order(
            db, auction.id, buyer_id, listing.seller_id, winner.price_cents, now
        )
        await queue.add(db, "won", auction.id, user_id=buyer_id)
        await queue.add(db, "sold", auction.id, user_id=listing.seller_id)
        losers = await db.scalars(
            select(AuctionBidder.user_id)
            .where(
                AuctionBidder.auction_id == auction.id,
                AuctionBidder.bidder_number.not_in((SELLER, winner.leader)),
                AuctionBidder.user_id.is_not(None),
            )
            .order_by(AuctionBidder.bidder_number)
        )
        for user_id in losers:
            await queue.add(db, "lost", auction.id, user_id=user_id)
    # PostgreSQL sends it when the transaction commits, and never if it does not.
    notice = json.dumps({"auction_id": auction.id})
    await db.execute(select(func.pg_notify(CHANNEL, notice)))


async def close_due(sessions: async_sessionmaker[AsyncSession]) -> None:
    """Closes each live auction whose end has passed, each in its own transaction. The worker calls
    this every 250 ms. One failure stops no other."""
    async with sessions() as db:
        due = await db.scalars(
            select(Auction.id).where(
                Auction.status == "live", Auction.ends_at <= await db_now(db)
            )
        )

    async def close_one(auction_id: int) -> None:
        async with sessions.begin() as db:
            await close(db, auction_id)

    results = await asyncio.gather(*map(close_one, due), return_exceptions=True)
    if errors := [result for result in results if isinstance(result, Exception)]:
        raise ExceptionGroup("some auctions did not close", errors)
