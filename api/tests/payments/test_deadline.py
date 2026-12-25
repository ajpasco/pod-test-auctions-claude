"""Orders left unpaid after 48 hours (REQ-8 AC4, AC9, REQ-7 AC2, AC4;
docs/mockup.html#b-unpaid, #s-order-unpaid, #m-unpaid), with BUG-216, BUG-236, BUG-238 and
BUG-240.

`api/local/stripe.py` stands in for Stripe. The webhook is not running here, so the stand-in's
events never arrive: only the sweep, or the buyer's return, settles an order."""

import asyncio
import os
import time
from collections.abc import AsyncIterator, Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
import stripe
from httpx import AsyncClient
from sqlalchemy import func, inspect, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from stripe.checkout import SessionService

from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, Notification, Order, PaymentEvent, User
from app.jobs import Job
from app.notify import queue
from app.notify.email import as_text
from app.notify.messages import KINDS
from app.payments import checkout, due, settle
from app.settings import get_settings
from tests.auctions.test_my_bids import bid, close_now, publish
from tests.payments.test_payment import (
    GOOD_CARD,
    check,
    headers_for,
    outside,
    pay,
    reread,
    session_id,
    start,
)
from tests.support.accounts import add_user
from tests.support.rows import every_row
from tests.support.servers import port, run, running, status, wait_until
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

LOT = 3255
README = Path(__file__).resolve().parents[3] / "README.md"
Sessions = async_sessionmaker[AsyncSession]


@pytest.fixture
async def sessions() -> AsyncIterator[Sessions]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


@pytest.fixture
async def theo(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_user(db, "Priya Raman")


@pytest.fixture
async def order(db: AsyncSession, theo: User, priya: User) -> Order:
    """Theo's lot, sold to Priya for $780, awaiting payment with 48 hours to pay."""
    ines = await add_user(db, "Ines Okafor")
    auction = await publish(db, theo, LOT)
    await bid(db, auction, ines, 770_00)
    await bid(db, auction, priya, 790_00)
    await close_now(db, auction)
    found = await db.scalar(select(Order).where(Order.auction_id == auction.id))
    assert found is not None
    return found


@pytest.fixture(scope="module")
def stand_in() -> Iterator[str]:
    url = f"http://127.0.0.1:{port(7)}"
    with running("local", env={"LOCAL_SERVICES_URL": url}):
        wait_until(lambda: status(f"{url}/healthz") == 200)
        yield url


@pytest.fixture(autouse=True)
def stripe_url(stand_in: str, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setattr(get_settings(), "local_services_url", stand_in)
    return stand_in


async def deadline_in(db: AsyncSession, order: Order, minutes: float) -> None:
    """Moves the order's deadline to this many minutes from the database's now."""
    await db.execute(
        update(Order)
        .where(Order.id == order.id)
        .values(pay_by_at=func.now() + timedelta(minutes=minutes))
    )
    await db.commit()


async def sweep(sessions: Sessions) -> list[tuple[str, str]]:
    """One minute's sweep, and every task it starts. Gives each task's name and status."""
    return [(task, state) for task, _, state in await run_tasks(sessions, sweep=True)]


async def stripe_session(stripe_url: str, session: str) -> dict[str, Any]:
    found = await outside("GET", f"{stripe_url}/stripe/v1/checkout/sessions/{session}")
    assert found.status_code == 200, found.text
    answer: dict[str, Any] = found.json()
    return answer


def order_key(order: Order) -> int:
    """The order's ID, read with no query, as a rollback has expired the row."""
    found: int = inspect(order).identity[0]
    return found


async def unpaid_emails(db: AsyncSession, order: Order) -> list[Notification]:
    order_id = order_key(order)
    await db.rollback()
    return list(
        await db.scalars(
            select(Notification).where(
                Notification.kind == "order_unpaid", Notification.subject_id == order_id
            )
        )
    )


async def payment_emails(db: AsyncSession, order: Order) -> list[Notification]:
    order_id = order_key(order)
    await db.rollback()
    return list(
        await db.scalars(
            select(Notification).where(
                Notification.kind == "payment_received",
                Notification.subject_id == order_id,
            )
        )
    )


async def test_48_hours_with_no_payment_make_the_order_unpaid_with_one_seller_email(
    db: AsyncSession, sessions: Sessions, theo: User, order: Order
) -> None:
    # Not yet: a minute is left.
    await deadline_in(db, order, 1)
    assert ("close_unpaid_order", "succeeded") not in await sweep(sessions)
    assert (await reread(db, order)).status == "awaiting_payment"

    # The first sweep after the deadline closes it.
    await deadline_in(db, order, -0.1)
    assert ("close_unpaid_order", "succeeded") in await sweep(sessions)
    order = await reread(db, order)
    assert order.status == "unpaid"
    assert order.paid_at is None

    (email,) = await unpaid_emails(db, order)
    assert email.user_id == theo.id
    written = await KINDS["order_unpaid"].write(db, email)
    assert written.subject == f"Lot {LOT} wasn’t paid for"
    assert written.heading == "The buyer didn’t pay"
    assert written.paragraphs == (
        (
            "Priya Raman didn’t pay within 48 hours, so the order is closed. You can list"
            " the item again."
        ),
    )
    assert written.button == "View order"
    assert written.path == f"/orders/{order.id}"
    words = as_text(written, KINDS["order_unpaid"], "https://lotline.test")
    assert "Turn off unpaid-order emails: https://lotline.test/settings" in words


async def test_paid_in_time_with_no_event_is_paid_not_unpaid(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
) -> None:
    url = await start(client, await headers_for(db, priya), order)
    assert (await pay(url, GOOD_CARD)).status_code == 303
    # The event never arrives, and the buyer never returns.
    await deadline_in(db, order, -1)
    await sweep(sessions)
    order = await reread(db, order)
    assert order.status == "paid"
    assert order.paid_at is not None
    assert len(await payment_emails(db, order)) == 2
    assert await unpaid_emails(db, order) == []


async def test_paid_on_a_late_page_a_minute_after_the_deadline_is_paid_not_unpaid(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    stripe_url: str,
) -> None:
    # A page made in the last half hour stays open for Stripe's 30 minutes, past the deadline.
    await deadline_in(db, order, 10)
    url = await start(client, await headers_for(db, priya), order)
    assert (await stripe_session(stripe_url, session_id(url)))["status"] == "open"
    await deadline_in(db, order, -1)
    # A minute after the deadline, before the sweep has closed the page.
    assert (await pay(url, GOOD_CARD)).status_code == 303
    await sweep(sessions)
    order = await reread(db, order)
    assert order.status == "paid"
    assert await unpaid_emails(db, order) == []


async def test_pay_after_the_deadline_is_refused_and_makes_no_stripe_session(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    order: Order,
    stripe_url: str,
) -> None:
    listed = f"{stripe_url}/stripe/v1/checkout/sessions"
    before = (await outside("GET", listed)).json()["data"]
    await deadline_in(db, order, -1)
    response = await client.post(
        f"/api/orders/{order.id}/payment", headers=await headers_for(db, priya)
    )
    assert response.status_code == 409
    assert response.json()["code"] == "order_closed"
    assert (await outside("GET", listed)).json()["data"] == before
    assert (await reread(db, order)).stripe_session_id is None


async def test_a_page_open_at_the_deadline_is_closed_and_nobody_can_pay_on_it(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    stripe_url: str,
) -> None:
    as_priya = await headers_for(db, priya)
    url = await start(client, as_priya, order)
    await deadline_in(db, order, -1)
    await sweep(sessions)
    assert (await stripe_session(stripe_url, session_id(url)))["status"] == "expired"
    order = await reread(db, order)
    assert order.status == "unpaid"

    late = await pay(url, GOOD_CARD)
    assert late.status_code == 200
    assert "This payment page has closed." in late.text
    assert await check(client, as_priya, order) == "not_paid"
    again = await client.post(f"/api/orders/{order.id}/payment", headers=as_priya)
    assert again.status_code == 409
    assert again.json()["code"] == "order_closed"
    assert (await reread(db, order)).status == "unpaid"


async def test_stripe_down_at_the_deadline_leaves_it_waiting_until_the_next_sweep(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    stripe_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = await start(client, await headers_for(db, priya), order)
    await deadline_in(db, order, -1)
    # Nothing answers on this port.
    monkeypatch.setattr(
        get_settings(), "local_services_url", f"http://127.0.0.1:{port(8)}"
    )
    before = await every_row(db)
    assert ("close_unpaid_order", "failed") in await sweep(sessions)
    assert await every_row(db) == before

    monkeypatch.setattr(get_settings(), "local_services_url", stripe_url)
    await sweep(sessions)
    assert (await reread(db, order)).status == "unpaid"
    assert (await stripe_session(stripe_url, session_id(url)))["status"] == "expired"
    assert len(await unpaid_emails(db, order)) == 1


async def test_a_worker_down_at_the_deadline_settles_it_on_its_first_sweep(
    db: AsyncSession, sessions: Sessions, order: Order
) -> None:
    # The worker was down for three hours after the deadline.
    await deadline_in(db, order, -180)
    await sweep(sessions)
    assert (await reread(db, order)).status == "unpaid"
    assert len(await unpaid_emails(db, order)) == 1


async def test_the_sweep_twice_makes_one_change_and_one_email(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
) -> None:
    await start(client, await headers_for(db, priya), order)
    await deadline_in(db, order, -1)
    await sweep(sessions)
    after_one = await every_row(db)
    await sweep(sessions)
    # The task itself, run twice more.
    job = Job("close_unpaid_order", {"order_id": order.id})
    await run_tasks(sessions, job)
    await run_tasks(sessions, job)
    assert await every_row(db) == after_one
    assert (await reread(db, order)).status == "unpaid"
    assert len(await unpaid_emails(db, order)) == 1


async def test_the_unpaid_email_turned_off_is_not_sent_and_the_order_still_changes(
    db: AsyncSession, sessions: Sessions, theo: User, order: Order
) -> None:
    await db.execute(
        update(User).where(User.id == theo.id).values(emails_off=["order_unpaid"])
    )
    await db.commit()
    await deadline_in(db, order, -1)
    await sweep(sessions)
    assert (await reread(db, order)).status == "unpaid"
    (email,) = await unpaid_emails(db, order)
    await run_tasks(sessions, queue.job(email.id))
    await db.refresh(email)
    assert email.sent_at is None
    assert email.skipped_at is not None


# BUG-240: Stripe's 24 hours, and the browser's 10 seconds.


async def test_a_page_ends_a_minute_inside_stripes_24_hours(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order, stripe_url: str
) -> None:
    now = await db.scalar(select(func.now()))
    assert now is not None
    later = now + timedelta(hours=48)
    assert checkout.ends_at(now, later) == now + timedelta(hours=23, minutes=59)
    # In the first 24 hours after the close too, a clock a little ahead of Stripe's is allowed.
    made = time.time()
    url = await start(client, await headers_for(db, priya), order)
    expires_at = (await stripe_session(stripe_url, session_id(url)))["expires_at"]
    assert expires_at <= made + 24 * 3600 - 50


async def test_one_shared_stripe_client() -> None:
    assert settle.stripe_client() is settle.stripe_client()


@pytest.fixture
async def silent() -> AsyncIterator[str]:
    """A server that takes each connection and never answers."""
    held: list[asyncio.StreamWriter] = []

    async def hold(_reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        held.append(writer)

    server = await asyncio.start_server(hold, "127.0.0.1", 0)
    host, number = server.sockets[0].getsockname()[:2]
    yield f"http://{host}:{number}"
    for writer in held:
        writer.close()
    server.close()


async def test_a_silent_stripe_answers_within_the_browsers_10_seconds(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    order: Order,
    silent: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    as_priya = await headers_for(db, priya)
    await start(client, as_priya, order)
    monkeypatch.setattr(get_settings(), "local_services_url", silent)
    for path in ("", "/check"):
        began = time.monotonic()
        response = await client.post(
            f"/api/orders/{order.id}/payment{path}", headers=as_priya
        )
        assert response.status_code == 503, path
        assert time.monotonic() - began < 10, path
    # A new page, with no session stored.
    await db.execute(
        update(Order).where(Order.id == order.id).values(stripe_session_id=None)
    )
    await db.commit()
    began = time.monotonic()
    response = await client.post(f"/api/orders/{order.id}/payment", headers=as_priya)
    assert response.status_code == 503
    assert time.monotonic() - began < 10


# BUG-216: a stored Stripe session that no longer exists.


async def test_the_stand_in_answers_a_missing_session_as_stripe_does(
    stripe_url: str,
) -> None:
    for method, path in (("GET", ""), ("POST", "/expire")):
        found = await outside(
            method, f"{stripe_url}/stripe/v1/checkout/sessions/cs_test_gone{path}"
        )
        assert found.status_code == 404
        error = found.json()["error"]
        assert error["type"] == "invalid_request_error"
        assert error["code"] == "resource_missing"


async def gone(db: AsyncSession, order: Order) -> None:
    """The order holds a session Stripe no longer has, as after the stand-in restarts, with an
    event about it still waiting."""
    await db.execute(
        update(Order)
        .where(Order.id == order.id)
        .values(stripe_session_id="cs_test_gone")
    )
    db.add(
        PaymentEvent(
            stripe_event_id="evt_gone",
            type="checkout.session.completed",
            stripe_session_id="cs_test_gone",
        )
    )
    await db.commit()


async def test_a_missing_session_is_no_session_and_the_order_can_be_paid(
    client: AsyncClient, db: AsyncSession, priya: User, order: Order
) -> None:
    await gone(db, order)
    as_priya = await headers_for(db, priya)
    assert await check(client, as_priya, order) == "not_paid"
    # Its events are answered, so the sweep stops retrying them.
    assert await due.due(db) == []
    url = await start(client, as_priya, order)
    assert (await reread(db, order)).stripe_session_id == session_id(url)
    assert (await pay(url, GOOD_CARD)).status_code == 303
    assert await check(client, as_priya, order) == "paid"


async def test_a_missing_session_at_the_deadline_makes_the_order_unpaid(
    db: AsyncSession, sessions: Sessions, order: Order
) -> None:
    await gone(db, order)
    await deadline_in(db, order, -1)
    await sweep(sessions)
    assert (await reread(db, order)).status == "unpaid"
    await db.rollback()
    waiting = await db.scalar(
        select(func.count())
        .select_from(PaymentEvent)
        .where(PaymentEvent.processed_at.is_(None))
    )
    assert waiting == 0


# BUG-236 and BUG-238: the sample data and the README's walks.


async def test_the_sample_order_can_be_paid_as_loaded(db: AsyncSession) -> None:
    assert run("bin/sample-data", env=dict(os.environ)).returncode == 0
    await db.rollback()
    found = (
        await db.execute(
            select(Order.status, Order.pay_by_at - func.now())
            .join(Auction, Auction.id == Order.auction_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == 1254)
        )
    ).one()
    status_now, left = found
    assert status_now == "awaiting_payment"
    # About a day to pay.
    assert timedelta(hours=23) < left < timedelta(hours=25)
    assert all(job.task != "close_unpaid_order" for job in await due.due(db))
    # It still closed after the lamp, which closed 4 days before.
    ends = {
        number: ends_at
        for number, ends_at in await db.execute(
            select(Listing.lot_number, Auction.ends_at)
            .join(Auction, Auction.listing_id == Listing.id)
            .where(Listing.lot_number.in_((1249, 1254)))
        )
    }
    assert ends[1249] < ends[1254]
    now = await db.scalar(select(func.now()))
    assert now is not None
    assert now - ends[1254] < timedelta(days=1, hours=1)


def readme_paragraph(start: str) -> str:
    (found,) = [
        line for line in README.read_text().splitlines() if line.startswith(start)
    ]
    return found


def test_the_readme_says_the_sample_sale_closed_a_day_before_with_no_sql() -> None:
    walk = README.read_text()
    assert "closed three days before" not in walk
    assert "interval '1 day'" not in walk
    assert "closed a day before" in readme_paragraph("To see a close")
    assert "closed a day before" in readme_paragraph("To pay")


def test_the_readme_catalog_walk_opens_filters_and_applies_them() -> None:
    catalog = readme_paragraph("The sample data publishes 15 lots")
    assert (
        "choose **Cameras**, open **Filters**, enter $2,600 as the highest price and"
        " choose **Apply**" in catalog
    )
    assert (
        "open **Filters**, choose **Scheduled** under **Show** and choose **Apply**"
        in (catalog)
    )
    search = readme_paragraph("To search")
    assert (
        "Open **Filters**, choose **Closed** under **Show** and choose **Apply**"
        in (search)
    )


# BUG-253: Stripe refuses to expire a page that is still open.


async def test_a_refused_close_of_an_open_page_leaves_it_waiting_until_the_next_sweep(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    stripe_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = await start(client, await headers_for(db, priya), order)
    # Sends the emails already waiting, so the refused sweep has nothing else to do.
    await sweep(sessions)
    await deadline_in(db, order, -1)

    async def refuse(*_args: object, **_kwargs: object) -> None:
        raise stripe.InvalidRequestError(
            "This Checkout Session cannot be expired right now.", None
        )

    with monkeypatch.context() as patched:
        patched.setattr(SessionService, "expire_async", refuse)
        before = await every_row(db)
        assert ("close_unpaid_order", "failed") in await sweep(sessions)
        assert await every_row(db) == before
    # The page is still open, so the buyer can still pay on it, and that payment counts.
    assert (await stripe_session(stripe_url, session_id(url)))["status"] == "open"
    assert (await pay(url, GOOD_CARD)).status_code == 303
    await sweep(sessions)
    order = await reread(db, order)
    assert order.status == "paid"
    assert await unpaid_emails(db, order) == []


async def test_a_refused_close_of_an_open_page_is_then_closed_and_unpaid(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    stripe_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = await start(client, await headers_for(db, priya), order)
    await deadline_in(db, order, -1)

    async def refuse(*_args: object, **_kwargs: object) -> None:
        raise stripe.InvalidRequestError(
            "This Checkout Session cannot be expired right now.", None
        )

    with monkeypatch.context() as patched:
        patched.setattr(SessionService, "expire_async", refuse)
        await sweep(sessions)
    assert (await reread(db, order)).status == "awaiting_payment"
    # Stripe accepts the next sweep's close.
    await sweep(sessions)
    assert (await stripe_session(stripe_url, session_id(url)))["status"] == "expired"
    assert (await reread(db, order)).status == "unpaid"
    assert len(await unpaid_emails(db, order)) == 1
