"""A live-mode Stripe key never runs payments, even as the first key the app uses (REQ-8 AC1,
AC10, AC11; REQ-3 AC10; BUG-388).

With a live key no payment page opens and no account or mode is kept: payments stop as for a key
of another account or mode, the team's log says the key is a live-mode key, and no order turns
Unpaid. A test key then restarts them, with each deadline moved by the stop."""

import logging
from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Order, StripeAccount, User
from tests.payments.test_account import (
    KEY,
    STOPPED,
    Sessions,
    buyers_view,
    deadline_in,
    order,
    pay_by,
    priya,
    sessions,
    stand_in,
    stop_began,
    stripe_url,
    sweep,
    theo,
    unpaid_emails,
    use_key,
)
from tests.payments.test_payment import headers_for, reread, start

__all__ = ["order", "priya", "sessions", "stand_in", "stripe_url", "theo"]

pytestmark = pytest.mark.anyio

LIVE = "sk_live_made-up-stripe"
RESTRICTED_LIVE = "rk_live_made-up-stripe"


async def kept_account(db: AsyncSession) -> str | None:
    """The account and mode the app keeps as its first, if any."""
    await db.rollback()
    return await db.scalar(select(StripeAccount.account))


def live_alerts(caplog: pytest.LogCaptureFixture) -> list[str]:
    """The team's error lines that name a live-mode key."""
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno >= logging.ERROR and "live-mode" in record.getMessage()
    ]


async def pay_answer(
    client: AsyncClient, db: AsyncSession, buyer: User, order_id: int
) -> tuple[int, dict[str, object]]:
    response = await client.post(
        f"/api/orders/{order_id}/payment", headers=await headers_for(db, buyer)
    )
    answer: dict[str, object] = response.json()
    return response.status_code, answer


@pytest.mark.parametrize("live_key", [LIVE, RESTRICTED_LIVE])
async def test_a_live_key_as_the_first_key_stops_pay_and_keeps_no_account(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    live_key: str,
) -> None:
    order_id = order.id
    caplog.set_level(logging.INFO)
    use_key(monkeypatch, live_key)
    code, answer = await pay_answer(client, db, priya, order_id)
    assert code == 409
    assert answer["code"] == "payments_stopped"
    assert answer["message"] == STOPPED
    assert (await reread(db, order)).stripe_session_id is None
    assert not await kept_account(db)
    assert (await buyers_view(client, db, priya, order_id))["payments_stopped"] is True
    told = live_alerts(caplog)
    assert len(told) == 1
    assert live_key not in told[0]


async def test_while_a_first_live_key_is_in_place_the_order_stays_awaiting_payment(
    db: AsyncSession,
    sessions: Sessions,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order_id = order.id
    use_key(monkeypatch, LIVE)
    await deadline_in(db, order, -1)
    await sweep(sessions)
    await sweep(sessions)
    assert (await reread(db, order)).status == "awaiting_payment"
    assert await unpaid_emails(db, order_id) == 0
    assert not await kept_account(db)


async def test_a_test_key_after_a_first_live_key_restarts_payments_and_moves_the_deadline(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order_id = order.id
    await deadline_in(db, order, 60)
    use_key(monkeypatch, LIVE)
    await sweep(sessions)
    before = await pay_by(db, order_id)
    await stop_began(db, 10)

    use_key(monkeypatch, KEY)
    await sweep(sessions)
    moved = await pay_by(db, order_id) - before
    assert timedelta(hours=10) <= moved < timedelta(hours=10, minutes=1)
    kept = await kept_account(db)
    assert kept is not None and kept.endswith(":test")
    order = await reread(db, order)
    url = await start(client, await headers_for(db, priya), order)
    assert url
    assert (await buyers_view(client, db, priya, order_id))["payments_stopped"] is False


async def test_a_live_key_after_a_test_key_stops_payments_and_says_live_mode(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    order_id = order.id
    await sweep(sessions)
    kept = await kept_account(db)
    assert kept is not None and kept.endswith(":test")
    caplog.set_level(logging.INFO)
    use_key(monkeypatch, LIVE)
    code, answer = await pay_answer(client, db, priya, order_id)
    assert (code, answer["code"]) == (409, "payments_stopped")
    assert (await reread(db, order)).stripe_session_id is None
    assert await kept_account(db) == kept
    assert len(live_alerts(caplog)) == 1


async def test_a_test_key_first_opens_the_payment_page(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    order: Order,
) -> None:
    url = await start(client, await headers_for(db, priya), order)
    assert url
    assert (await reread(db, order)).stripe_session_id is not None
    kept = await kept_account(db)
    assert kept is not None and kept.endswith(":test")
