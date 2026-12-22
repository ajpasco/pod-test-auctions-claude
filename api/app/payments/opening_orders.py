"""The order a sale makes, in the same transaction as the close (REQ-8 AC1, AC3)."""

from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Order
from app.payments import fees

# How long the winner has to pay, from the close.
TO_PAY = timedelta(hours=48)


async def open_order(
    db: AsyncSession,
    auction_id: int,
    buyer_id: int,
    seller_id: int,
    final_price_cents: int,
    closed_at: datetime,
) -> Order:
    """Makes the sold auction's one order, awaiting payment. The caller holds the auction's row
    lock, and commits."""
    fee, owed = fees.split(final_price_cents)
    order = Order(
        auction_id=auction_id,
        buyer_id=buyer_id,
        seller_id=seller_id,
        final_price_cents=final_price_cents,
        fee_cents=fee,
        seller_amount_cents=owed,
        pay_by_at=closed_at + TO_PAY,
    )
    db.add(order)
    await db.flush()
    return order
