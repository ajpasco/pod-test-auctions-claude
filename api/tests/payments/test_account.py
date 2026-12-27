"""The Stripe account and mode may not change (REQ-8 AC10, AC11, BUG-256).

A key for another account, or for the other mode, stops payments: Pay and the buyer's return say
why, the buyer's order says so in place of Pay, the team is told once, and no order turns Unpaid.
When the key is put back, payments restart and each deadline moves by the length of the stop. A
new key for the same account keeps working, for pages made before it too.

`api/local/stripe.py` stands in for Stripe. Its keys `made-up-stripe` and `made-up-stripe.2` are
two keys for one account, and `other-sandbox` is another account. AC10's part about older pages
is proven here only against the stand-in: `docs/deploy.md` has the launch check for a real
sandbox."""

import logging
from collections.abc import AsyncIterator, Iterator
from datetime import datetime, timedelta

import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.engine import make_engine, make_sessions
from app.db.models import Notification, Order, User
from app.settings import get_settings
from tests.auctions.test_my_bids import bid, close_now, publish
from tests.payments.test_payment import (
    GOOD_CARD,
    headers_for,
    outside,
    pay,
    reread,
    session_id,
    start,
)
from tests.support.accounts import add_user
from tests.support.servers import port, running, status, wait_until
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

LOT = 3256
KEY = "made-up-stripe"
SAME_ACCOUNT = "made-up-stripe.2"
OTHER_ACCOUNT = "other-sandbox"
LIVE_MODE = "sk_live_made-up-stripe"
STOPPED = (
    "Payments are stopped because the app's payment account changed. The team has been"
    " told. This order won't turn Unpaid while payments are stopped, and your time to pay"
    " moves on by the length of the stop."
)
Sessions = async_sessionmaker[AsyncSession]


@pytest.fixture(scope="module")
def stand_in() -> Iterator[str]:
    url = f"http://127.0.0.1:{port(7)}"
    with running("local", env={"LOCAL_SERVICES_URL": url}):
        wait_until(lambda: status(f"{url}/healthz") == 200)
        yield url


@pytest.fixture(autouse=True)
def stripe_url(stand_in: str, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setattr(get_settings(), "local_services_url", stand_in)
    use_key(monkeypatch, KEY)
    return stand_in


@pytest.fixture
async def sessions() -> AsyncIterator[Sessions]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_user(db, "Priya Raman")


@pytest.fixture
async def theo(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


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


def use_key(monkeypatch: pytest.MonkeyPatch, key: str) -> None:
    """The app now runs with this `STRIPE_SECRET_KEY`, as after a restart with it."""
    monkeypatch.setattr(get_settings(), "stripe_secret_key", SecretStr(key))


async def sweep(sessions: Sessions) -> list[tuple[str, str]]:
    return [(task, state) for task, _, state in await run_tasks(sessions, sweep=True)]


async def deadline_in(db: AsyncSession, order: Order, minutes: float) -> None:
    await db.execute(
        update(Order)
        .where(Order.id == order.id)
        .values(pay_by_at=func.now() + timedelta(minutes=minutes))
    )
    await db.commit()


async def unpaid_emails(db: AsyncSession, order_id: int) -> int:
    await db.rollback()
    found = await db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.kind == "order_unpaid", Notification.subject_id == order_id)
    )
    return int(found or 0)


async def buyers_view(
    client: AsyncClient, db: AsyncSession, buyer: User, order_id: int
) -> dict[str, object]:
    response = await client.get(
        f"/api/orders/{order_id}", headers=await headers_for(db, buyer)
    )
    assert response.status_code == 200, response.text
    view: dict[str, object] = response.json()
    return view


def alerts(caplog: pytest.LogCaptureFixture) -> list[str]:
    """What the team was told: error lines, which reach Sentry and its email."""
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno >= logging.ERROR and "payments" in record.getMessage().lower()
    ]


async def test_the_stand_in_gives_each_key_its_account_and_only_that_accounts_sessions(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    order: Order,
    stripe_url: str,
) -> None:
    def keyed(key: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {key}"}

    accounts = [
        (
            await outside("GET", f"{stripe_url}/stripe/v1/account", headers=keyed(key))
        ).json()["id"]
        for key in (KEY, SAME_ACCOUNT, OTHER_ACCOUNT, LIVE_MODE)
    ]
    assert accounts[0] == accounts[1] == accounts[3]
    assert accounts[2] != accounts[0]

    made = session_id(await start(client, await headers_for(db, priya), order))
    page = f"{stripe_url}/stripe/v1/checkout/sessions/{made}"
    assert (await outside("GET", page, headers=keyed(SAME_ACCOUNT))).status_code == 200
    missing = await outside("GET", page, headers=keyed(OTHER_ACCOUNT))
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "resource_missing"


# The bug: a key for another account, while the buyer has the old page open.


async def test_a_page_paid_while_the_key_is_another_accounts_is_paid_once_it_is_back(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order_id = order.id
    url = await start(client, await headers_for(db, priya), order)
    use_key(monkeypatch, OTHER_ACCOUNT)
    # The buyer pays on the page they had open, which is in the first account.
    assert (await pay(url, GOOD_CARD)).status_code == 303
    await deadline_in(db, order, -1)
    await sweep(sessions)
    assert (await reread(db, order)).status == "awaiting_payment"
    assert await unpaid_emails(db, order_id) == 0
    # No second page was made in the other account.
    assert (await reread(db, order)).stripe_session_id == session_id(url)

    use_key(monkeypatch, KEY)
    await sweep(sessions)
    order = await reread(db, order)
    assert order.status == "paid"
    assert await unpaid_emails(db, order_id) == 0


async def test_another_accounts_key_stops_pay_and_the_return_with_the_reason(
    client: AsyncClient,
    db: AsyncSession,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    as_priya = await headers_for(db, priya)
    url = await start(client, as_priya, order)
    use_key(monkeypatch, OTHER_ACCOUNT)
    for path in ("", "/check"):
        response = await client.post(
            f"/api/orders/{order.id}/payment{path}", headers=as_priya
        )
        assert response.status_code == 409, path
        assert response.json()["code"] == "payments_stopped", path
        assert response.json()["message"] == STOPPED, path
    assert (await reread(db, order)).stripe_session_id == session_id(url)


async def test_another_accounts_key_with_no_page_yet_makes_none(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The account is first seen with the right key, before any page.
    await sweep(sessions)
    use_key(monkeypatch, OTHER_ACCOUNT)
    response = await client.post(
        f"/api/orders/{order.id}/payment", headers=await headers_for(db, priya)
    )
    assert response.json()["code"] == "payments_stopped"
    assert (await reread(db, order)).stripe_session_id is None


async def test_while_stopped_only_the_buyer_hears_so_and_others_get_the_usual_refusal(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    theo: User,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """BUG-309: who may pay is settled before the account is checked."""
    await sweep(sessions)
    use_key(monkeypatch, OTHER_ACCOUNT)
    ines = await add_user(db, "Ines Okafor 2")
    as_ines = await headers_for(db, ines)
    as_theo = await headers_for(db, theo)
    as_priya = await headers_for(db, priya)
    for path in ("", "/check"):
        address = f"/api/orders/{order.id}/payment{path}"
        third = await client.post(address, headers=as_ines)
        assert third.status_code == 404, path
        assert third.json()["code"] == "order_not_found", path
        missing = await client.post(
            f"/api/orders/{order.id + 1000}/payment{path}", headers=as_priya
        )
        assert missing.status_code == 404, path
        assert missing.json()["code"] == "order_not_found", path
        seller = await client.post(address, headers=as_theo)
        assert seller.status_code == 403, path
        assert seller.json()["code"] == "not_the_buyer", path
        buyer = await client.post(address, headers=as_priya)
        assert buyer.status_code == 409, path
        assert buyer.json()["code"] == "payments_stopped", path
    assert (await reread(db, order)).stripe_session_id is None


async def test_another_mode_for_the_same_account_also_stops_payments(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await start(client, await headers_for(db, priya), order)
    use_key(monkeypatch, LIVE_MODE)
    response = await client.post(
        f"/api/orders/{order.id}/payment", headers=await headers_for(db, priya)
    )
    assert response.json()["code"] == "payments_stopped"
    await deadline_in(db, order, -1)
    await sweep(sessions)
    assert (await reread(db, order)).status == "awaiting_payment"


async def test_while_stopped_no_order_turns_unpaid_even_with_no_page(
    db: AsyncSession,
    sessions: Sessions,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order_id = order.id
    await sweep(sessions)
    use_key(monkeypatch, OTHER_ACCOUNT)
    await deadline_in(db, order, -1)
    await sweep(sessions)
    await sweep(sessions)
    assert (await reread(db, order)).status == "awaiting_payment"
    assert await unpaid_emails(db, order_id) == 0


async def test_the_buyers_order_says_why_in_place_of_pay_and_the_team_is_told_once(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    theo: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    order_id = order.id
    await sweep(sessions)
    assert (await buyers_view(client, db, priya, order_id))["payments_stopped"] is False

    caplog.set_level(logging.INFO)
    use_key(monkeypatch, OTHER_ACCOUNT)
    await sweep(sessions)
    await sweep(sessions)
    await client.post(
        f"/api/orders/{order_id}/payment", headers=await headers_for(db, priya)
    )
    assert (await buyers_view(client, db, priya, order_id))["payments_stopped"] is True
    told = alerts(caplog)
    assert len(told) == 1
    # The alert names no key.
    assert KEY not in told[0] and OTHER_ACCOUNT not in told[0]
    # The seller's order has no Pay, and no such field.
    seller = await client.get(
        f"/api/orders/{order_id}", headers=await headers_for(db, theo)
    )
    assert "payments_stopped" not in seller.json()

    use_key(monkeypatch, KEY)
    await sweep(sessions)
    assert (await buyers_view(client, db, priya, order_id))["payments_stopped"] is False


# AC11: the deadline moves by the length of the stop.


async def stop_began(db: AsyncSession, hours_ago: float) -> None:
    """The stop began this many hours ago."""
    await db.execute(
        text(
            "UPDATE stripe_accounts SET stopped_at = now() - make_interval(secs => :s)"
        ),
        {"s": hours_ago * 3600},
    )
    await db.commit()


async def pay_by(db: AsyncSession, order_id: int) -> datetime:
    await db.rollback()
    found = await db.scalar(select(Order.pay_by_at).where(Order.id == order_id))
    assert found is not None
    return found


async def test_on_restart_each_deadline_moves_by_the_length_of_the_stop_once(
    db: AsyncSession,
    sessions: Sessions,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order_id = order.id
    await deadline_in(db, order, 60)
    await sweep(sessions)
    use_key(monkeypatch, OTHER_ACCOUNT)
    await sweep(sessions)
    before = await pay_by(db, order_id)
    await stop_began(db, 10)

    use_key(monkeypatch, KEY)
    await sweep(sessions)
    moved = await pay_by(db, order_id) - before
    assert timedelta(hours=10) <= moved < timedelta(hours=10, minutes=1)
    # A second sweep moves nothing more.
    await sweep(sessions)
    assert await pay_by(db, order_id) - before == moved


async def test_an_order_sold_during_the_stop_moves_only_by_its_part_of_it(
    db: AsyncSession,
    sessions: Sessions,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order_id = order.id
    await sweep(sessions)
    use_key(monkeypatch, OTHER_ACCOUNT)
    await sweep(sessions)
    # Sold 2 hours ago, into a stop that began 10 hours ago.
    await deadline_in(db, order, 46 * 60)
    before = await pay_by(db, order_id)
    await stop_began(db, 10)

    use_key(monkeypatch, KEY)
    await sweep(sessions)
    moved = await pay_by(db, order_id) - before
    assert (
        timedelta(hours=2) - timedelta(minutes=1)
        <= moved
        < timedelta(hours=2, minutes=1)
    )


async def test_an_order_past_its_old_deadline_can_be_paid_after_the_restart(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order_id = order.id
    await sweep(sessions)
    use_key(monkeypatch, OTHER_ACCOUNT)
    await sweep(sessions)
    await deadline_in(db, order, -60)
    await stop_began(db, 3)
    await sweep(sessions)

    use_key(monkeypatch, KEY)
    await sweep(sessions)
    order = await reread(db, order)
    assert order.status == "awaiting_payment"
    url = await start(client, await headers_for(db, priya), order)
    assert (await pay(url, GOOD_CARD)).status_code == 303
    assert (
        await client.post(
            f"/api/orders/{order_id}/payment/check",
            headers=await headers_for(db, priya),
        )
    ).json()["state"] == "paid"


# AC10: a new key for the same account still works.


async def test_a_new_key_for_the_same_account_reads_and_pays_the_page_made_before_it(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    as_priya = await headers_for(db, priya)
    url = await start(client, as_priya, order)
    use_key(monkeypatch, SAME_ACCOUNT)
    # Pay gives the same page, which the new key still reads.
    assert await start(client, as_priya, order) == url
    assert (await pay(url, GOOD_CARD)).status_code == 303
    response = await client.post(
        f"/api/orders/{order.id}/payment/check", headers=as_priya
    )
    assert response.json()["state"] == "paid"
    assert (await buyers_view(client, db, priya, order.id))["payments_stopped"] is False


async def test_a_new_key_for_the_same_account_still_closes_an_unpaid_order(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    priya: User,
    order: Order,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await start(client, await headers_for(db, priya), order)
    use_key(monkeypatch, SAME_ACCOUNT)
    await deadline_in(db, order, -1)
    await sweep(sessions)
    assert (await reread(db, order)).status == "unpaid"
