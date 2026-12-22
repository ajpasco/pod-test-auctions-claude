"""Revealing the sealed maximums at the close, so anyone can recompute the result (REQ-10 AC3)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Bid, BidSeal
from app.log import entries, seals
from app.settings import get_settings


async def reveal(db: AsyncSession, auction_id: int, now: datetime) -> None:
    """Adds the entry that gives each bid's maximum and salt, in bid order, and marks each seal
    revealed. Only `closing.close` calls this, holding the auction's row lock. The caller
    commits."""
    rows = await db.execute(
        select(Bid.sequence, Bid.maximum_cents, BidSeal)
        .join(BidSeal, BidSeal.bid_id == Bid.id)
        .where(Bid.auction_id == auction_id)
        .order_by(Bid.sequence)
    )
    key = get_settings().seal_key
    shown = []
    for sequence, maximum_cents, sealed in rows:
        salt = seals.decrypt_salt(sealed.encrypted_salt, key)
        shown.append({"bid": sequence, "maximum": maximum_cents, "salt": salt})
        sealed.revealed_at = now
    await entries.add(db, auction_id, "revealed", {"bids": shown})
