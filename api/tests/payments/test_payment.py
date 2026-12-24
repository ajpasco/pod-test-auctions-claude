"""Paying for an order in test mode, on the payment provider's page (REQ-8 AC2, AC5, AC6, AC7,
REQ-7 AC2, REQ-11; docs/mockup.html#b-order, #b-confirming, #b-paid, #b-declined, #m-paid,
#m-paid-seller).

`api/local/stripe.py` stands in for Stripe, so every test here runs it."""

import asyncio
import hashlib
import hmac
import json
import logging
import re
import time
from collections.abc import Iterator

import httpx
import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import csrf
from app.db.models import Notification, Order, PaymentEvent, User
from app.notify.messages import KINDS
from app.payments import due, settle
from app.settings import get_settings
from tests.auctions.test_my_bids import bid, close_now, publish
from tests.support.accounts import add_user, sign_in
from tests.support.servers import port, running, status, wait_until

pytestmark = pytest.mark.anyio

GOOD_CARD = "4242424242424242"
# "4242" or "cvc" with no letter or digit touching either side, so a timestamp's
# microseconds, a hash or a random key that happens to hold them doesn't count.
CARD_TEXT = re.compile(r"(?<![A-Za-z0-9])(?:4242|cvc)(?![A-Za-z0-9])")
DECLINED_CARD = "4000000000000002"
ORIGIN = get_settings().app_origin
LOT = 3254


@pytest.fixture
async def theo(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_user(db, "Priya Raman")


@pytest.fixture
async def ines(db: AsyncSession) -> User:
    return await add_user(db, "Ines Okafor")


@pytest.fixture
async def order(db: AsyncSession, theo: User, priya: User, ines: User) -> Order:
    """Theo's lot, sold to Priya for $780, with a $39 fee and $741 owed."""
    auction = await publish(db, theo, LOT)
    await bid(db, auction, ines, 770_00)
    await bid(db, auction, priya, 790_00)
    await close_now(db, auction)
    found = await db.scalar(select(Order).where(Order.auction_id == auction.id))
    assert found is not None
    return found


@pytest.fixture(scope="module")
def stand_in() -> Iterator[str]:
    """The stand-ins of `api/local/`, on a port of this worktree's own."""
    url = f"http://127.0.0.1:{port(7)}"
    with running("local", env={"LOCAL_SERVICES_URL": url}):
        wait_until(lambda: status(f"{url}/healthz") == 200)
        yield url


@pytest.fixture(autouse=True)
def stripe_url(stand_in: str, monkeypatch: pytest.MonkeyPatch) -> str:
    """The app calls the stand-in in place of Stripe."""
    monkeypatch.setattr(get_settings(), "local_services_url", stand_in)
    return stand_in


async def headers_for(db: AsyncSession, user: User) -> dict[str, str]:
    """The headers of the user's browser, for a change."""
    session = await sign_in(db, user)
    token = csrf.token_for(session["Cookie"].partition("=")[2])
    return {**session, "Origin": ORIGIN, "X-CSRF-Token": token}


async def start(client: AsyncClient, headers: dict[str, str], order: Order) -> str:
    response = await client.post(f"/api/orders/{order.id}/payment", headers=headers)
    assert response.status_code == 200, response.text
    url: str = response.json()["url"]
    return url


async def check(client: AsyncClient, headers: dict[str, str], order: Order) -> str:
    response = await client.post(
        f"/api/orders/{order.id}/payment/check", headers=headers
    )
    assert response.status_code == 200, response.text
    state: str = response.json()["state"]
    return state


async def outside(method: str, url: str, **options: object) -> httpx.Response:
    """A call from outside the app, such as the buyer's browser on Stripe's page."""
    async with httpx.AsyncClient(timeout=10) as browser:
        return await browser.request(method, url, **options)  # type: ignore[arg-type]


async def pay(url: str, card: str) -> httpx.Response:
    """Enters a card on the stand-in's payment page, as the buyer would."""
    return await outside("POST", url, data={"card": card})


async def reread(db: AsyncSession, order: Order) -> Order:
    await db.refresh(order)
    return order


async def payment_emails(db: AsyncSession, order: Order) -> list[Notification]:
    return list(
        await db.scalars(
            select(Notification)
            .where(
                Notification.kind == "payment_received",
                Notification.subject_id == order.id,
            )
            .order_by(Notification.user_id)
        )
    )


def event(event_id: str, kind: str, session_id: str) -> bytes:
    return json.dumps(
        {
            "id": event_id,
            "object": "event",
            "type": kind,
            "created": int(time.time()),
            "data": {"object": {"id": session_id, "object": "checkout.session"}},
        }
    ).encode()


def signature(body: bytes, secret: str | None = None) -> str:
    """The Stripe-Signature header Stripe would send."""
    key = secret or get_settings().stripe_webhook_secret.get_secret_value()
    stamp = int(time.time())
    mac = hmac.new(key.encode(), f"{stamp}.".encode() + body, hashlib.sha256)
    return f"t={stamp},v1={mac.hexdigest()}"


async def deliver(
    client: AsyncClient, body: bytes, sign: str | None = "right"
) -> httpx.Response:
    headers = {"Content-Type": "application/json"}
    if sign == "right":
        headers["Stripe-Signature"] = signature(body)
    elif sign is not None:
        headers["Stripe-Signature"] = sign
    return await client.post("/api/stripe/webhook", content=body, headers=headers)


def session_id(url: str) -> str:
    return url.rstrip("/").rpartition("/")[2]


async def test_a_good_test_card_pays_the_order_with_one_email_each(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    theo: User,
    order: Order,
    stripe_url: str,
) -> None:
    as_priya = await headers_for(db, priya)
    url = await start(client, as_priya, order)
    # The card is entered on the provider's page, never the app's (REQ-8 AC5).
    assert url.startswith(f"{stripe_url}/stripe/pay/")

    paid = await pay(url, GOOD_CARD)
    assert paid.status_code == 303
    back = paid.headers["location"]
    assert back.startswith(f"{ORIGIN}/orders/{order.id}")

    # Back in the app, the result is asked for until Stripe gives it.
    assert await check(client, as_priya, order) == "paid"
    order = await reread(db, order)
    assert order.status == "paid"
    assert order.paid_at is not None
    assert order.fee_cents == 39_00
    assert order.seller_amount_cents == 741_00

    emails = await payment_emails(db, order)
    assert sorted(email.user_id or 0 for email in emails) == sorted((priya.id, theo.id))
    by_user = {
        email.user_id: await KINDS["payment_received"].write(db, email)
        for email in emails
        if email.user_id is not None
    }
    to_priya, to_theo = by_user[priya.id], by_user[theo.id]
    assert to_priya.subject == f"Payment received for Lot {LOT}"
    assert to_priya.heading == "Payment received"
    assert to_priya.paragraphs == (
        f"You paid $780 for Lot {LOT} in test mode. You can now rate Theo Lindqvist.",
    )
    assert to_priya.button == "View order"
    assert to_priya.path == f"/orders/{order.id}"
    assert to_theo.subject == f"Priya Raman paid for Lot {LOT}"
    assert to_theo.heading == "Payment received"
    assert to_theo.paragraphs == (
        (
            f"Priya Raman paid $780 for Lot {LOT} in test mode. After the $39 fee,"
            " you’re owed $741."
        ),
    )
    assert to_theo.path == f"/orders/{order.id}"
    assert KINDS["payment_received"].turn_off == "Turn off payment emails"

    # The order's own answer now says Paid, with when.
    found = (await client.get(f"/api/orders/{order.id}", headers=as_priya)).json()
    assert found["status"] == "paid"
    assert found["paid_at"] is not None


@pytest.mark.parametrize("how", ["declined", "left"])
async def test_a_declined_or_abandoned_payment_leaves_the_order_waiting(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    order: Order,
    how: str,
) -> None:
    as_priya = await headers_for(db, priya)
    url = await start(client, as_priya, order)
    if how == "declined":
        refused = await pay(url, DECLINED_CARD)
        # Stripe keeps the buyer on its page and says why.
        assert refused.status_code == 402
        assert "Your card was declined." in refused.text
    # Either way the buyer comes back with nothing paid.
    assert await check(client, as_priya, order) == "not_paid"
    order = await reread(db, order)
    assert order.status == "awaiting_payment"
    assert order.paid_at is None
    assert await payment_emails(db, order) == []
    # And can try again, on the same page.
    assert await start(client, as_priya, order) == url


async def test_the_same_event_three_times_and_events_out_of_order_record_one_payment(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order
) -> None:
    as_priya = await headers_for(db, priya)
    url = await start(client, as_priya, order)
    session = session_id(url)
    assert (await pay(url, GOOD_CARD)).status_code == 303
    completed = event("evt_completed", "checkout.session.completed", session)
    # An expired event for the same session, sent late and out of order.
    expired = event("evt_expired", "checkout.session.expired", session)

    for body in (completed, expired, completed, completed, expired):
        response = await deliver(client, body)
        assert response.status_code in (200, 204), response.text
    stored = list(await db.scalars(select(PaymentEvent)))
    assert sorted(row.stripe_event_id for row in stored) == [
        "evt_completed",
        "evt_expired",
    ]
    assert {row.stripe_session_id for row in stored} == {session}

    # The sweep, the task run twice and the buyer's return all settle the same payment.
    jobs = await due.due(db)
    assert [(job.task, job.ids) for job in jobs] == [
        ("settle_payment", {"order_id": order.id})
    ]
    await settle.settle(db, order.id)
    first = (await reread(db, order)).paid_at
    await settle.settle(db, order.id)
    assert await check(client, as_priya, order) == "paid"
    order = await reread(db, order)
    assert order.status == "paid"
    assert order.paid_at == first
    assert order.final_price_cents == 780_00
    assert order.fee_cents == 39_00
    assert order.seller_amount_cents == 741_00
    assert len(await payment_emails(db, order)) == 2
    # Each event is done with, so the sweep leaves them.
    assert await due.due(db) == []


@pytest.mark.parametrize(
    "sign", [None, "t=1,v1=0000", "made-up", "wrong secret"], ids=str
)
async def test_an_event_with_a_bad_or_missing_signature_is_refused(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order, sign: str | None
) -> None:
    as_priya = await headers_for(db, priya)
    url = await start(client, as_priya, order)
    body = event("evt_forged", "checkout.session.completed", session_id(url))
    if sign == "wrong secret":
        sign = signature(body, "whsec_someone-else")
    response = await deliver(client, body, sign)
    assert response.status_code == 400
    assert response.json()["code"] == "bad_signature"
    assert await db.scalar(select(func.count()).select_from(PaymentEvent)) == 0
    order = await reread(db, order)
    assert order.status == "awaiting_payment"
    assert await payment_emails(db, order) == []


async def test_a_signed_event_settles_the_order_with_no_return(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order
) -> None:
    """The buyer closes the tab on Stripe's page: the event alone pays the order."""
    url = await start(client, await headers_for(db, priya), order)
    assert (await pay(url, GOOD_CARD)).status_code == 303
    body = event("evt_alone", "checkout.session.completed", session_id(url))
    assert (await deliver(client, body)).status_code in (200, 204)
    for job in await due.due(db):
        assert job.task == "settle_payment"
        await settle.settle(db, job.ids["order_id"])
    assert (await reread(db, order)).status == "paid"


async def test_the_order_becomes_paid_when_the_event_never_arrives_but_the_buyer_returns(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order
) -> None:
    as_priya = await headers_for(db, priya)
    url = await start(client, as_priya, order)
    assert (await pay(url, GOOD_CARD)).status_code == 303
    assert await db.scalar(select(func.count()).select_from(PaymentEvent)) == 0
    assert await check(client, as_priya, order) == "paid"
    assert (await reread(db, order)).status == "paid"
    assert len(await payment_emails(db, order)) == 2


async def test_pay_in_two_tabs_gives_one_open_stripe_session(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order, stripe_url: str
) -> None:
    as_priya = await headers_for(db, priya)
    before = (await outside("GET", f"{stripe_url}/stripe/v1/checkout/sessions")).json()[
        "data"
    ]
    urls = await asyncio.gather(*(start(client, as_priya, order) for _ in range(2)))
    again = await start(client, as_priya, order)
    assert urls[0] == urls[1] == again
    after = (await outside("GET", f"{stripe_url}/stripe/v1/checkout/sessions")).json()[
        "data"
    ]
    made = [s for s in after if s["id"] not in {b["id"] for b in before}]
    assert [s["id"] for s in made] == [session_id(again)]
    assert made[0]["client_reference_id"] == str(order.id)
    assert made[0]["amount_total"] == 780_00
    assert (await reread(db, order)).stripe_session_id == session_id(again)


async def test_an_expired_session_is_replaced_by_a_new_one(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order, stripe_url: str
) -> None:
    as_priya = await headers_for(db, priya)
    first = await start(client, as_priya, order)
    expired = await outside(
        "POST", f"{stripe_url}/stripe/v1/checkout/sessions/{session_id(first)}/expire"
    )
    expired.raise_for_status()
    second = await start(client, as_priya, order)
    assert second != first
    assert (await reread(db, order)).stripe_session_id == session_id(second)


async def test_the_seller_a_third_account_and_a_visitor_cannot_pay(
    client: AsyncClient, db: AsyncSession, theo: User, ines: User, order: Order
) -> None:
    for path in ("", "/check"):
        address = f"/api/orders/{order.id}/payment{path}"
        as_theo = await client.post(address, headers=await headers_for(db, theo))
        assert as_theo.status_code == 403, path
        assert as_theo.json()["code"] == "not_the_buyer"
        as_ines = await client.post(address, headers=await headers_for(db, ines))
        assert as_ines.status_code == 404, path
        assert as_ines.json()["code"] == "order_not_found"
        visitor = await client.post(address, headers={"Origin": ORIGIN})
        assert visitor.status_code == 401, path
    order = await reread(db, order)
    assert order.stripe_session_id is None
    assert order.status == "awaiting_payment"


async def test_a_suspended_buyer_can_still_pay(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order
) -> None:
    await db.execute(
        update(User).where(User.id == priya.id).values(suspended_at=func.now())
    )
    await db.commit()
    as_priya = await headers_for(db, priya)
    url = await start(client, as_priya, order)
    assert (await pay(url, GOOD_CARD)).status_code == 303
    assert await check(client, as_priya, order) == "paid"


async def test_a_paid_or_unpaid_order_cannot_be_paid_again(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order
) -> None:
    as_priya = await headers_for(db, priya)
    for status_now, code in (("paid", "order_paid"), ("unpaid", "order_closed")):
        await db.execute(
            update(Order).where(Order.id == order.id).values(status=status_now)
        )
        await db.commit()
        response = await client.post(
            f"/api/orders/{order.id}/payment", headers=as_priya
        )
        assert response.status_code == 409, status_now
        assert response.json()["code"] == code
    # Past the deadline, before the sweep marks it Unpaid, no page is made either (REQ-8 AC9).
    await db.execute(
        update(Order)
        .where(Order.id == order.id)
        .values(
            status="awaiting_payment",
            pay_by_at=func.now() - text("interval '1 minute'"),
        )
    )
    await db.commit()
    response = await client.post(f"/api/orders/{order.id}/payment", headers=as_priya)
    assert response.status_code == 409
    assert response.json()["code"] == "order_closed"
    assert (await reread(db, order)).stripe_session_id is None


async def test_when_stripe_is_down_the_shared_message_and_the_order_still_waits(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    order: Order,
    stripe_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    as_priya = await headers_for(db, priya)
    # Nothing answers on this port.
    down = f"http://127.0.0.1:{port(8)}"

    async def expect_shared_message(path: str) -> None:
        response = await client.post(
            f"/api/orders/{order.id}/payment{path}", headers=as_priya
        )
        assert response.status_code == 503, path
        assert response.json()["code"] == "payments_unavailable"
        assert response.json()["message"] == "That didn't go through. Try again."

    # No payment page can be made.
    monkeypatch.setattr(get_settings(), "local_services_url", down)
    await expect_shared_message("")
    order = await reread(db, order)
    assert order.status == "awaiting_payment"
    assert order.stripe_session_id is None

    # A page made while Stripe was up can be neither reopened nor checked.
    monkeypatch.setattr(get_settings(), "local_services_url", stripe_url)
    url = await start(client, as_priya, order)
    monkeypatch.setattr(get_settings(), "local_services_url", down)
    for path in ("", "/check"):
        await expect_shared_message(path)
    order = await reread(db, order)
    assert order.status == "awaiting_payment"
    assert order.paid_at is None
    assert order.stripe_session_id == session_id(url)


async def test_only_stripes_references_are_kept_with_no_card_details(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    order: Order,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    as_priya = await headers_for(db, priya)
    url = await start(client, as_priya, order)
    assert (await pay(url, GOOD_CARD)).status_code == 303
    body = event("evt_ref", "checkout.session.completed", session_id(url))
    assert (await deliver(client, body)).status_code in (200, 204)
    assert await check(client, as_priya, order) == "paid"

    order = await reread(db, order)
    assert order.stripe_session_id == session_id(url)
    assert order.stripe_session_id.startswith("cs_")
    tables = (
        await db.scalars(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        )
    ).all()
    for table in tables:
        rows = (
            await db.scalars(text(f'SELECT row_to_json(t)::text FROM "{table}" t'))
        ).all()
        for row in rows:
            for secret in (GOOD_CARD, "exp_month"):
                assert secret not in row, table
            assert not CARD_TEXT.search(row), table
    assert GOOD_CARD not in caplog.text
    assert not CARD_TEXT.search(caplog.text)


def test_card_text_check_catches_card_details_but_not_chance_digits() -> None:
    for found in ('{"last4": "4242"}', "4242 4242 4242 4242", "cvc_check"):
        assert CARD_TEXT.search(found), found
    assert not CARD_TEXT.search("2026-12-24T18:29:58.984242+00:00")
