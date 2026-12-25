"""Finding a bid by its receipt code, and a bidder's own receipts (REQ-10 AC6, AC8, AC10, AC13).
Anyone may look a code up. The answer names no one, and a bid's maximum stays sealed from everyone
but its bidder until the close reveals it in the log."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, AuctionBidder, Bid, Listing, LogEntry
from app.log.errors import ReceiptNotFound
from app.log.public_log import Entry

# Once closed, the log has revealed every maximum, so a receipt may show its own.
REVEALED = ("sold", "unsold")


@dataclass(frozen=True)
class Found:
    auction_id: int
    lot_number: int
    title: str
    status: str
    ends_at: datetime
    bid_number: int
    code: str
    accepted_at: datetime
    entry: Entry
    maximum_cents: int | None


@dataclass(frozen=True)
class Saved:
    code: str
    lot_number: int
    title: str


def normal(code: str) -> str:
    """A code as typed, with spaces around it or in capitals, as the app writes it."""
    return code.strip().lower()


async def find(db: AsyncSession, code: str, viewer_id: int | None) -> Found:
    """The bid with this receipt code, on a published lot. Raises ReceiptNotFound."""
    row = (
        await db.execute(
            select(Bid, Auction, Listing, AuctionBidder.user_id)
            .join(Auction, Auction.id == Bid.auction_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .join(
                AuctionBidder,
                (AuctionBidder.auction_id == Bid.auction_id)
                & (AuctionBidder.bidder_number == Bid.bidder_number),
            )
            .where(Bid.receipt_code == normal(code), Listing.status == "published")
        )
    ).first()
    if row is None:
        raise ReceiptNotFound
    bid, auction, listing, bidder = row
    entry = await db.scalar(
        select(LogEntry).where(
            LogEntry.auction_id == auction.id,
            LogEntry.kind == "bid",
            LogEntry.data["bid"].as_integer() == bid.sequence,
        )
    )
    if entry is None or listing.lot_number is None:
        raise ReceiptNotFound
    own = viewer_id is not None and bidder == viewer_id
    return Found(
        auction_id=auction.id,
        lot_number=listing.lot_number,
        title=listing.title or "",
        status=auction.status,
        ends_at=auction.ends_at,
        bid_number=bid.sequence,
        code=bid.receipt_code,
        accepted_at=bid.accepted_at,
        entry=Entry(
            seq=entry.sequence,
            kind=entry.kind,
            data=entry.data,
            previous=entry.previous_fingerprint,
            hash=entry.fingerprint,
        ),
        maximum_cents=bid.maximum_cents if own or auction.status in REVEALED else None,
    )


async def saved(db: AsyncSession, user_id: int) -> list[Saved]:
    """The user's own receipts, newest first."""
    rows = await db.execute(
        select(Bid.receipt_code, Listing.lot_number, Listing.title)
        .join(
            AuctionBidder,
            (AuctionBidder.auction_id == Bid.auction_id)
            & (AuctionBidder.bidder_number == Bid.bidder_number),
        )
        .join(Auction, Auction.id == Bid.auction_id)
        .join(Listing, Listing.id == Auction.listing_id)
        .where(AuctionBidder.user_id == user_id, Listing.status == "published")
        .order_by(Bid.accepted_at.desc(), Bid.id.desc())
    )
    return [
        Saved(code=code, lot_number=lot, title=title or "")
        for code, lot, title in rows
        if lot is not None
    ]
