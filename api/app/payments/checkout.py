"""Stripe's payment page for an order: a Checkout session (REQ-8 AC1, AC5, AC9)."""

from datetime import datetime, timedelta

import stripe
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from stripe.params.checkout import SessionCreateParams

from app.db.models import Auction, Listing, User
from app.payments import account, settle
from app.payments.errors import OrderClosed, OrderPaid, PaymentsUnavailable
from app.settings import get_settings

# Stripe closes a session between 30 minutes and 24 hours after making it [46]. The minute more,
# and the minute less, allow for the time the call takes and a database clock a little ahead of
# Stripe's (BUG-240).
SHORTEST = timedelta(minutes=31)
LONGEST = timedelta(hours=24) - timedelta(minutes=1)


def ends_at(now: datetime, pay_by_at: datetime) -> datetime:
    """At the deadline or 24 hours from now, whichever is sooner, but never under Stripe's
    minimum. The deadline sweep closes a later one at the deadline."""
    return max(min(pay_by_at, now + LONGEST), now + SHORTEST)


async def start(db: AsyncSession, order_id: int, user: User) -> str:
    """The address of the order's open payment page. One that is still open is reused, so two
    tabs share it, and a new one is made only once it has expired. None is made after the
    deadline. The order's row lock keeps a second tab waiting until the first has its session,
    and Stripe's library gives its own retries an idempotency key. None is made, and no page
    read, while payments are stopped (REQ-8 AC10). Only the buyer is told payments are stopped,
    and Stripe is asked nothing before the user is known to be the buyer (BUG-309)."""
    await settle.buyers_order(db, order_id, user, lock=False)
    await account.ensure(db)
    order = await settle.buyers_order(db, order_id, user)
    if order.status == "paid":
        raise OrderPaid
    now: datetime = (await db.execute(select(func.clock_timestamp()))).scalar_one()
    if order.status != "awaiting_payment" or order.pay_by_at <= now:
        raise OrderClosed

    previous = order.stripe_session_id
    # A session Stripe no longer has counts as none (BUG-216).
    session = await settle.read_session(previous) if previous else None
    if session is not None:
        if session.status == "open" and session.url:
            return session.url
        if session.status == "complete":
            # Paid in another tab, and not yet settled. Its emails go with the next sweep.
            await settle.record(db, order, session)
            await db.commit()
            raise OrderPaid

    title = await db.scalar(
        select(Listing.title)
        .join(Auction, Auction.listing_id == Listing.id)
        .where(Auction.id == order.auction_id)
    )
    origin = get_settings().app_origin
    params: SessionCreateParams = {
        "mode": "payment",
        "line_items": [
            {
                "quantity": 1,
                "price_data": {
                    "currency": "usd",
                    "unit_amount": order.final_price_cents,
                    "product_data": {"name": title or "Lotline order"},
                },
            }
        ],
        "client_reference_id": str(order.id),
        "metadata": {"order_id": str(order.id)},
        "success_url": f"{origin}/orders/{order.id}?payment=returned",
        "cancel_url": f"{origin}/orders/{order.id}?payment=left",
        "expires_at": int(ends_at(now, order.pay_by_at).timestamp()),
    }
    try:
        made = await settle.call(
            settle.stripe_client().v1.checkout.sessions.create_async(params)
        )
    except stripe.InvalidRequestError as error:
        raise PaymentsUnavailable from error
    if not made.url:
        raise PaymentsUnavailable
    order.stripe_session_id = made.id
    await db.commit()
    return made.url
