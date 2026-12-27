"""The result of a payment. Stripe is called only from `app/payments/` (REQ-8 AC2, AC5)."""

import asyncio
from collections.abc import Awaitable
from dataclasses import dataclass, field
from typing import Literal

import stripe
from sqlalchemy import Select, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Order, PaymentEvent, User
from app.jobs import Job
from app.notify import queue
from app.payments import account
from app.payments.errors import (
    NotTheBuyer,
    OrderNotFound,
    PaymentsStopped,
    PaymentsUnavailable,
)
from app.settings import get_settings

# Seconds to wait for each Stripe call before giving the shared message. Pay makes at most two,
# so its whole wait stays under the browser's 10 seconds (REQ-12 AC1, BUG-240).
TIMEOUT_SECONDS = 4

State = Literal["confirming", "paid", "not_paid"]


@dataclass(frozen=True)
class Outcome:
    """How the payment stands, and the emails to start once it is committed."""

    state: State
    jobs: list[Job] = field(default_factory=list)


_shared: tuple[tuple[object, ...], stripe.StripeClient] | None = None


def stripe_client() -> stripe.StripeClient:
    """Stripe, or `api/local/stripe.py` standing in for it on a developer's computer. One client
    is shared, with its connections, for as long as the settings and the event loop stay the
    same. Its own retry would double the wait, so it makes none."""
    global _shared
    settings = get_settings()
    secret = settings.stripe_secret_key.get_secret_value()
    local = settings.local_services_url
    key = (secret, local, asyncio.get_running_loop())
    if _shared is None or _shared[0] != key:
        client = stripe.StripeClient(
            secret,
            base_addresses={"api": f"{local}/stripe"} if local else {},
            http_client=stripe.HTTPXClient(timeout=TIMEOUT_SECONDS),
            max_network_retries=0,
        )
        _shared = (key, client)
    return _shared[1]


async def call[T](request: Awaitable[T]) -> T:
    """One Stripe call, within its seconds. Any failure is the shared message, apart from a
    refused request, which the caller reads."""
    try:
        async with asyncio.timeout(TIMEOUT_SECONDS):
            return await request
    except stripe.InvalidRequestError:
        raise
    except (stripe.StripeError, TimeoutError) as error:
        raise PaymentsUnavailable from error


def locked(order_id: int) -> Select[Order]:
    """The order's row, read again under its lock, whatever the session already holds."""
    return (
        select(Order)
        .where(Order.id == order_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def buyers_order(
    db: AsyncSession, order_id: int, user: User, *, lock: bool = True
) -> Order:
    """The order, locked until the commit, if the user bought it. The seller is told only the
    buyer can pay, and anyone else that there is no such order (REQ-8 AC8). A suspended buyer
    can still pay. With `lock=False` it only checks, unlocked, so the check can come before
    `account.ensure`, which may commit (BUG-309)."""
    query = locked(order_id)
    if not lock:
        query = select(Order).where(Order.id == order_id)
    order = await db.scalar(query)
    if order is None or user.id not in (order.buyer_id, order.seller_id):
        raise OrderNotFound
    if user.id != order.buyer_id:
        raise NotTheBuyer
    return order


async def read_session(session_id: str) -> stripe.checkout.Session | None:
    """The session, or None when Stripe no longer has it, as after a sandbox is replaced or the
    stand-in restarts (BUG-216)."""
    try:
        return await call(
            stripe_client().v1.checkout.sessions.retrieve_async(session_id)
        )
    except stripe.InvalidRequestError as error:
        if error.code == "resource_missing":
            return None
        raise PaymentsUnavailable from error


async def close_session(session_id: str) -> stripe.checkout.Session | None:
    """Closes the session's payment page, so nobody can pay on it [47], and gives the session as
    it then stands: expired, or complete if it was paid first. None when Stripe no longer has
    it. If Stripe refuses the close and the page is still open, nothing is decided, and the
    next sweep tries again (BUG-253)."""
    session = await read_session(session_id)
    if session is None or session.status != "open":
        return session
    try:
        return await call(stripe_client().v1.checkout.sessions.expire_async(session_id))
    except stripe.InvalidRequestError as error:
        # Usually it stopped being open in the meantime: paid, or expired by Stripe.
        session = await read_session(session_id)
        if session is not None and session.status == "open":
            raise PaymentsUnavailable from error
        return session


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
        session = await read_session(order.stripe_session_id)
        outcome = (
            Outcome("not_paid") if session is None else await record(db, order, session)
        )
    else:
        outcome = Outcome("paid" if order.status == "paid" else "not_paid")
    await mark_processed(db, order)
    return outcome


async def settle(db: AsyncSession, order_id: int) -> Outcome:
    """Asks Stripe about an order's payment and records the result. The webhook's task, the
    buyer's return and the deadline sweep each call it, any number of times [48]. While payments
    are stopped it changes nothing, and the order's events wait for the restart (REQ-8 AC10)."""
    try:
        await account.ensure(db)
    except PaymentsStopped:
        return Outcome("not_paid")
    order = await db.scalar(locked(order_id))
    if order is None:
        return Outcome("not_paid")
    outcome = await _settle_locked(db, order)
    await db.commit()
    return outcome


async def mark_processed(db: AsyncSession, order: Order) -> None:
    """Every event about the order's session is answered, so the sweep leaves it."""
    await db.execute(
        update(PaymentEvent)
        .where(
            PaymentEvent.stripe_session_id == order.stripe_session_id,
            PaymentEvent.processed_at.is_(None),
        )
        .values(processed_at=func.now())
    )


async def check(db: AsyncSession, order_id: int, user: User) -> Outcome:
    """The buyer is back from Stripe's page: settles their order now, so it does not wait for
    the event (REQ-8 AC6). Refused while payments are stopped (REQ-8 AC10), once the user is
    known to be the buyer (BUG-309)."""
    await buyers_order(db, order_id, user, lock=False)
    await account.ensure(db)
    order = await buyers_order(db, order_id, user)
    outcome = await _settle_locked(db, order)
    await db.commit()
    return outcome
