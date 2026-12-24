"""What is due among orders. The minute sweep calls `due`."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Order, PaymentEvent
from app.jobs import Job


async def due(db: AsyncSession) -> list[Job]:
    """A settle for each order with a payment event not yet processed, because a lost task or a
    queue that was down must not lose a payment (rule 8). Orders past their deadline come with
    STR-45."""
    orders = await db.scalars(
        select(Order.id)
        .join(PaymentEvent, PaymentEvent.stripe_session_id == Order.stripe_session_id)
        .where(PaymentEvent.processed_at.is_(None))
        .distinct()
        .order_by(Order.id)
    )
    return [Job("settle_payment", {"order_id": order_id}) for order_id in orders]
