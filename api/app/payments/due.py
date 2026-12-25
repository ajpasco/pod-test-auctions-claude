"""What is due among orders. The minute sweep calls `due`."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Order, PaymentEvent
from app.jobs import Job
from app.payments import account
from app.payments.errors import PaymentsStopped, PaymentsUnavailable


async def due(db: AsyncSession) -> list[Job]:
    """A settle for each order with a payment event not yet processed, because a lost task or a
    queue that was down must not lose a payment (rule 8), and a close for each order still
    awaiting payment past its deadline, however late the worker is (REQ-8 AC4, AC9). While an
    order awaits payment, or payments are stopped, it first checks the Stripe account, so a stop
    shows on the buyer's order and a restart moves the deadlines within a minute (REQ-8 AC10,
    AC11). No close is due while payments are stopped."""
    awaiting = await db.scalar(
        select(Order.id).where(Order.status == "awaiting_payment").limit(1)
    )
    if awaiting is not None or await account.stopped(db):
        try:
            await account.ensure(db)
        except PaymentsStopped, PaymentsUnavailable:
            # Stopped, as `stopped` now says, or Stripe can't say which account: each close
            # asks again, and changes nothing until it can.
            pass
    orders = await db.scalars(
        select(Order.id)
        .join(PaymentEvent, PaymentEvent.stripe_session_id == Order.stripe_session_id)
        .where(PaymentEvent.processed_at.is_(None))
        .distinct()
        .order_by(Order.id)
    )
    if await account.stopped(db):
        return [Job("settle_payment", {"order_id": order_id}) for order_id in orders]
    overdue = await db.scalars(
        select(Order.id)
        .where(
            Order.status == "awaiting_payment",
            Order.pay_by_at <= func.clock_timestamp(),
        )
        .order_by(Order.id)
    )
    return [Job("settle_payment", {"order_id": order_id}) for order_id in orders] + [
        Job("close_unpaid_order", {"order_id": order_id}) for order_id in overdue
    ]
