"""Orders nobody paid in time (REQ-8 AC4, AC9)."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs import Job
from app.notify import queue
from app.payments import account, settle
from app.payments.errors import PaymentsStopped


async def close(db: AsyncSession, order_id: int) -> list[Job]:
    """Closes an order whose 48 hours have passed. First its open payment page is closed and
    Stripe is asked, under the order's row lock, so a payment Stripe completed before that close
    counts, however late its event (REQ-8 AC9). Only then is an order with no payment marked
    Unpaid, for good, with one email to the seller. If Stripe cannot be reached nothing changes,
    and the next sweep tries again. While payments are stopped nothing changes either (REQ-8
    AC10, AC11). Running it twice changes nothing more. Gives the emails to start once it is
    committed."""
    try:
        await account.ensure(db)
    except PaymentsStopped:
        return []
    order = await db.scalar(settle.locked(order_id))
    now = (await db.execute(select(func.clock_timestamp()))).scalar_one()
    if order is None or order.status != "awaiting_payment" or order.pay_by_at > now:
        await db.rollback()
        return []
    if order.stripe_session_id is not None:
        session = await settle.close_session(order.stripe_session_id)
        await settle.mark_processed(db, order)
        if session is not None:
            outcome = await settle.record(db, order, session)
            if outcome.state != "not_paid":
                # Paid, or paid and still being confirmed, which the next sweep looks at again.
                await db.commit()
                return outcome.jobs
    order.status = "unpaid"
    email = await queue.add(db, "order_unpaid", order.id, user_id=order.seller_id)
    await db.commit()
    return [email]
