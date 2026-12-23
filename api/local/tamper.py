"""Spoils one closed sample auction, as a changed database would, so anyone can see a failed check
(STR-34, REQ-10 AC11). For a developer's computer only:

    bin/tamper <lot> maximum <bid> <dollars>   changes a bid's revealed maximum in the log
    bin/tamper <lot> winner <bidder>           records another winner, and leaves the log alone
    bin/tamper <lot> remove <bid>              removes a bid's entry from the log

The log's trigger refuses every change to an entry, so this turns it off for its one change, in the
same transaction, and on again. That is why it lives here, outside `app/`, where nothing may change
a log entry. Fingerprints stay as the app wrote them, so the checks see the change. bin/sample-data
does not put it back: reset the database as README.md says."""

import asyncio
import os
import sys

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Bid, Listing, LogEntry
from app.settings import DatabaseSettings, load

USAGE = (
    "usage: bin/tamper <lot> maximum <bid> <dollars>\n"
    "       bin/tamper <lot> winner <bidder>\n"
    "       bin/tamper <lot> remove <bid>"
)


async def change_maximum(db: AsyncSession, lot: int, bid: int, cents: int) -> None:
    """Gives bid `bid` the maximum `cents` in the reveal entry, so it no longer matches its seal."""
    auction = await _closed(db, lot)
    reveal = await db.scalar(
        select(LogEntry).where(
            LogEntry.auction_id == auction.id, LogEntry.kind == "revealed"
        )
    )
    bids = list((reveal.data if reveal else {}).get("bids", []))
    place = next((n for n, each in enumerate(bids) if each.get("bid") == bid), None)
    if reveal is None or place is None:
        raise SystemExit(f"Lot {lot} has no bid {bid}.")
    async with _unlocked(db):
        await db.execute(
            text(
                "UPDATE log_entries SET data = jsonb_set(data, :path, to_jsonb(:cents))"
                " WHERE auction_id = :auction AND sequence = :seq"
            ),
            {
                "path": ["bids", str(place), "maximum"],
                "cents": cents,
                "auction": auction.id,
                "seq": reveal.sequence,
            },
        )


async def change_winner(db: AsyncSession, lot: int, bidder: int) -> None:
    """Records bidder `bidder` as the winner, at the same price, and leaves the log as it is."""
    auction = await _closed(db, lot)
    best = await db.scalar(
        select(Bid.id)
        .where(Bid.auction_id == auction.id, Bid.bidder_number == bidder)
        .order_by(Bid.maximum_cents.desc(), Bid.sequence.desc())
        .limit(1)
    )
    if best is None:
        raise SystemExit(f"Lot {lot} has no bidder {bidder}.")
    auction.leading_bid_id = best
    await db.commit()


async def remove_bid(db: AsyncSession, lot: int, bid: int) -> None:
    """Removes bid `bid`'s entry from the log, leaving a gap the entry after it shows."""
    auction = await _closed(db, lot)
    seq = await db.scalar(
        select(LogEntry.sequence).where(
            LogEntry.auction_id == auction.id,
            LogEntry.kind == "bid",
            LogEntry.data["bid"].as_integer() == bid,
        )
    )
    if seq is None:
        raise SystemExit(f"Lot {lot} has no bid {bid}.")
    async with _unlocked(db):
        await db.execute(
            text(
                "DELETE FROM log_entries WHERE auction_id = :auction AND sequence = :seq"
            ),
            {"auction": auction.id, "seq": seq},
        )


async def _closed(db: AsyncSession, lot: int) -> Auction:
    auction = await db.scalar(
        select(Auction)
        .join(Listing, Listing.id == Auction.listing_id)
        .where(Listing.lot_number == lot)
        .execution_options(populate_existing=True)
    )
    if auction is None:
        raise SystemExit(f"There is no lot {lot}.")
    if auction.status != "sold":
        raise SystemExit(f"Lot {lot} is {auction.status}. Pick a lot that has closed.")
    return auction


class _unlocked:
    """The log's trigger off for one change, in one transaction that turns it on again."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def __aenter__(self) -> None:
        await self.db.execute(
            text("ALTER TABLE log_entries DISABLE TRIGGER log_entries_append_only")
        )

    async def __aexit__(self, failed: object, *_: object) -> None:
        if failed:
            await self.db.rollback()
            return
        await self.db.execute(
            text("ALTER TABLE log_entries ENABLE TRIGGER log_entries_append_only")
        )
        await self.db.commit()


def _whole(value: str) -> int:
    if not value.isdigit():
        raise SystemExit(USAGE)
    return int(value)


async def _change(db: AsyncSession, arguments: list[str]) -> str:
    match arguments:
        case [lot, "maximum", bid, dollars]:
            await change_maximum(db, _whole(lot), _whole(bid), _whole(dollars) * 100)
            return f"Lot {lot}: bid {bid}'s maximum is now ${dollars}."
        case [lot, "winner", bidder]:
            await change_winner(db, _whole(lot), _whole(bidder))
            return f"Lot {lot}: the recorded winner is now Bidder {bidder}."
        case [lot, "remove", bid]:
            await remove_bid(db, _whole(lot), _whole(bid))
            return f"Lot {lot}: bid {bid}'s entry is gone from the log."
    raise SystemExit(USAGE)


async def main(arguments: list[str]) -> str:
    # Refused before any setting is read: a production setting never decides whether this runs.
    if os.environ.get("APP_ENV") != "local":
        raise SystemExit(
            "This command runs only on a developer's computer, with APP_ENV=local."
        )
    settings = load(DatabaseSettings)
    settings.refuse_outside_local("This command")
    engine = make_engine(settings.database_url.get_secret_value())
    try:
        async with make_sessions(engine)() as db:
            done = await _change(db, arguments)
    finally:
        await engine.dispose()
    return f"{done} Select Verify result on the lot to see the check fail."


if __name__ == "__main__":
    print(asyncio.run(main(sys.argv[1:])))
