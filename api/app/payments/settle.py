"""The result of a payment. Stripe is called only from `app/payments/` (REQ-8 AC2, AC5)."""

from dataclasses import dataclass, field
from typing import Literal

import stripe
from sqlalchemy import Select, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Order, PaymentEvent, User
from app.jobs import Job
from app.notify import queue
from app.payments.errors import NotTheBuyer, OrderNotFound, PaymentsUnavailable
from app.settings import get_settings

# Seconds to wait for Stripe before giving the shared message.
TIMEOUT_SECONDS = 20

State = Literal["confirming", "paid", "not_paid"]


@dataclass(frozen=True)
class Outcome:
    """How the payment stands, and the emails to start once it is committed."""

    state: State
    jobs: list[Job] = field(default_factory=list)


def stripe_client() -> stripe.StripeClient:
    """Stripe, or `api/local/stripe.py` standing in for it on a developer's computer."""
    settings = get_settings()
    local = settings.local_services_url
    return stripe.StripeClient(
        settings.stripe_secret_key.get_secret_value(),
        base_addresses={"api": f"{local}/stripe"} if local else {},
        http_client=stripe.HTTPXClient(timeout=TIMEOUT_SECONDS),
        max_network_retries=1,
    )


def _locked(order_id: int) -> Select[Order]:
    """The order's row, read again under its lock, whatever the session already holds."""
    return (
        select(Order)
        .where(Order.id == order_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def buyers_order(db: AsyncSession, order_id: int, user: User) -> Order:
    """The order, locked until the commit, if the user bought it. The seller is told only the
    buyer can pay, and anyone else that there is no such order (REQ-8 AC8). A suspended buyer
    can still pay."""
    order = await db.scalar(_locked(order_id))
    if order is None or user.id not in (order.buyer_id, order.seller_id):
        raise OrderNotFound
    if user.id != order.buyer_id:
        raise NotTheBuyer
    return order


async def read_session(session_id: str) -> stripe.checkout.Session:
    try:
        return await stripe_client().v1.checkout.sessions.retrieve_async(session_id)
    except stripe.StripeError as error:
        raise PaymentsUnavailable from error


async def record(
    db: AsyncSession, order: Order, session: stripe.checkout.Session
) -> Outcome:
    """Marks the locked order Paid if Stripe says this session is paid and the order still awaits
    payment, with one email to each side. Gives the same result however often it runs."""
    if order.status == "paid":
        return Outcome("paid")
    if order.status != "awaiting_payment" or session.id != order.stripe_session_id:
        return Outcome("not_paid")
    if session.status == "complete" and session.payment_status == "paid":
        order.status = "paid"
        order.paid_at = await db.scalar(select(func.clock_timestamp()))
        jobs = [
            await queue.add(db, "payment_received", order.id, user_id=user_id)
            for user_id in (order.buyer_id, order.seller_id)
        ]
        return Outcome("paid", jobs)
    if session.status == "complete":
        return Outcome("confirming")
    return Outcome("not_paid")


async def _settle_locked(db: AsyncSession, order: Order) -> Outcome:
    if order.stripe_session_id is None:
        return Outcome("paid" if order.status == "paid" else "not_paid")
    if order.status == "awaiting_payment":
        outcome = await record(db, order, await read_session(order.stripe_session_id))
    else:
        outcome = Outcome("paid" if order.status == "paid" else "not_paid")
    # Every event about this session is now answered, so the sweep leaves it.
    await db.execute(
        update(PaymentEvent)
        .where(
            PaymentEvent.stripe_session_id == order.stripe_session_id,
            PaymentEvent.processed_at.is_(None),
        )
        .values(processed_at=func.now())
    )
    return outcome


async def settle(db: AsyncSession, order_id: int) -> Outcome:
    """Asks Stripe about an order's payment and records the result. The webhook's task, the
    buyer's return and the deadline sweep each call it, any number of times [48]."""
    order = await db.scalar(_locked(order_id))
    if order is None:
        return Outcome("not_paid")
    outcome = await _settle_locked(db, order)
    await db.commit()
    return outcome


async def check(db: AsyncSession, order_id: int, user: User) -> Outcome:
    """The buyer is back from Stripe's page: settles their order now, so it does not wait for
    the event (REQ-8 AC6)."""
    order = await buyers_order(db, order_id, user)
    outcome = await _settle_locked(db, order)
    await db.commit()
    return outcome
