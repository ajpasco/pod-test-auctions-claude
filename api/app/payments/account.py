"""The Stripe account and mode may not change (REQ-8 AC10, AC11, BUG-256).

The first account and mode the app uses are kept. A new key for the same account works on, for
payment pages made before it too. A key for another account, or for the other mode, would read
none of the pages already made: Stripe answers `resource_missing` for each, which counts as no
page (BUG-216), so a payment made on one would be lost. So such a key stops payments instead,
says why and tells the team once, and no order turns Unpaid. When the key is put back, payments
restart and each deadline moves by the length of the stop.

A live-mode key never runs payments, even as the first key (REQ-8 AC1, REQ-3 AC10, BUG-388):
Stripe is not asked about it, and payments stop as for another account's key. If no key was used
before it, the kept row has no account (`NO_ACCOUNT`) and only its stop, so the first test key is
kept and moves the deadlines."""

import logging
from datetime import datetime

import stripe
from sqlalchemy import Select, func, literal, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Order, StripeAccount
from app.payments import settle
from app.payments.errors import PaymentsStopped, PaymentsUnavailable
from app.payments.opening_orders import TO_PAY
from app.settings import get_settings

log = logging.getLogger(__name__)

# The account and mode of each key this process has asked Stripe about. A new key needs a
# restart, so each is asked once.
_known: dict[tuple[str, str | None], str] = {}
LIVE_PREFIXES = ("sk_live_", "rk_live_")
# The kept row's account while only a live-mode key has been used: none is kept yet.
NO_ACCOUNT = ""


def _is_live(secret: str) -> bool:
    return secret.startswith(LIVE_PREFIXES)


async def key_account() -> str:
    """The running key's account and mode, as `acct_…:test` or `acct_…:live`."""
    settings = get_settings()
    secret = settings.stripe_secret_key.get_secret_value()
    asked = (secret, settings.local_services_url)
    if asked not in _known:
        try:
            found = await settle.call(
                settle.stripe_client().v1.accounts.retrieve_current_async()
            )
        except stripe.InvalidRequestError as error:
            raise PaymentsUnavailable from error
        mode = "live" if _is_live(secret) else "test"
        _known[asked] = f"{found.id}:{mode}"
    return _known[asked]


def _row() -> Select[StripeAccount]:
    return select(StripeAccount).execution_options(populate_existing=True)


async def ensure(db: AsyncSession) -> None:
    """Returns while payments may go on. Raises PaymentsStopped while the key is a live-mode key
    or points to another account or mode than the first, and PaymentsUnavailable when Stripe
    cannot say which. The first call with a test key keeps the account, the first to see a live
    key or another account stops payments and tells the team, and the first to see a right key
    back restarts them. Each of those commits, so call it before taking
    an order's row lock."""
    live = _is_live(get_settings().stripe_secret_key.get_secret_value())
    account = NO_ACCOUNT if live else await key_account()
    kept = await db.scalar(_row())
    if (
        not live
        and kept is not None
        and kept.account == account
        and kept.stopped_at is None
    ):
        return
    if kept is None:
        await db.execute(
            insert(StripeAccount)
            .values(id=1, account=account)
            .on_conflict_do_nothing(index_elements=["id"])
        )
    kept = await db.scalar(_row().with_for_update())
    if kept is None:
        raise PaymentsUnavailable
    now: datetime = (await db.execute(select(func.clock_timestamp()))).scalar_one()
    if not live and kept.account in (account, NO_ACCOUNT):
        kept.account = account
        if kept.stopped_at is not None:
            await _move_deadlines(db, kept.stopped_at, now)
            kept.stopped_at = None
            await db.commit()
            log.info(
                "Payments restarted: the Stripe key is for the first account again"
            )
        else:
            await db.commit()
        return
    first_to_see = kept.stopped_at is None
    if first_to_see:
        kept.stopped_at = now
    await db.commit()
    if first_to_see:
        if live:
            log.error(
                "Payments stopped: the Stripe key is a live-mode key, and only test mode is"
                " used (REQ-8 AC1). Put back a test-mode key."
            )
        else:
            log.error(
                "Payments stopped: the Stripe key points to another account or mode than"
                " the one the app first used (REQ-8 AC10). Put back a key for that account."
            )
    raise PaymentsStopped


async def _move_deadlines(
    db: AsyncSession, stopped_at: datetime, now: datetime
) -> None:
    """Each order still awaiting payment gets the part of the stop it was open for: all of it,
    or, sold during the stop, the time since its sale (REQ-8 AC11)."""
    sold_at = Order.pay_by_at - TO_PAY
    await db.execute(
        update(Order)
        .where(Order.status == "awaiting_payment")
        .values(
            pay_by_at=Order.pay_by_at
            + (literal(now) - func.greatest(literal(stopped_at), sold_at))
        )
    )


async def stopped(db: AsyncSession) -> bool:
    """Payments are stopped, as last seen. Asks Stripe nothing."""
    since = await db.scalar(select(StripeAccount.stopped_at))
    return since is not None
