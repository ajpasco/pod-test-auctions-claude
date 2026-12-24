"""The events Stripe sends to the webhook. Each is stored once, by its ID (REQ-8 AC2) [13]."""

import stripe
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Order, PaymentEvent
from app.jobs import Job
from app.payments.errors import BadSignature
from app.settings import get_settings

# The Checkout session's events. Any other is answered and ignored.
KINDS = frozenset(
    {
        "checkout.session.completed",
        "checkout.session.async_payment_succeeded",
        "checkout.session.async_payment_failed",
        "checkout.session.expired",
    }
)


async def receive(db: AsyncSession, body: bytes, signature: str | None) -> Job | None:
    """Verifies Stripe's signature over the raw body before reading anything, then stores the
    event. Gives the task that settles its order, or None when the event was already stored or is
    about no order. Stripe may send an event twice and in any order, so the task asks Stripe
    itself and trusts nothing in the event but the session's ID."""
    secret = get_settings().stripe_webhook_secret.get_secret_value()
    if not signature:
        raise BadSignature
    try:
        event = stripe.Webhook.construct_event(body, signature, secret)
    except (stripe.SignatureVerificationError, ValueError) as error:
        raise BadSignature from error
    session = event.data.object
    session_id = getattr(session, "id", None)
    if (
        event.type not in KINDS
        or getattr(session, "object", None) != "checkout.session"
        or not isinstance(session_id, str)
    ):
        return None
    added = await db.scalar(
        insert(PaymentEvent)
        .values(stripe_event_id=event.id, type=event.type, stripe_session_id=session_id)
        .on_conflict_do_nothing()
        .returning(PaymentEvent.stripe_event_id)
    )
    order_id = await db.scalar(
        select(Order.id).where(Order.stripe_session_id == session_id)
    )
    await db.commit()
    if added is None or order_id is None:
        return None
    return Job("settle_payment", {"order_id": order_id})
