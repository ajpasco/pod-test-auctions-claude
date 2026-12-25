"""An admin finds an account and suspends or restores it with a reason (STR-49: REQ-11 AC1, AC3,
AC5, AC6; docs/mockup.html#a-accounts, #a-suspend, #a-restore). A suspended account can sign in
and pay, but cannot bid, sell, rate or invite. Its accepted bids stand, its Live listings continue
and its Scheduled ones are cancelled. Also BUG-85: a bid already waiting for the account's lock
when the suspension commits is refused."""

import asyncio
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AdminAction, Auction, Listing, LogEntry, Order, User
from app.main import app
from app.settings import get_settings
from tests.accounts.test_profiles import sale
from tests.admin.test_invites import add_admin, browser
from tests.auctions.test_bidding import bidder_for
from tests.auctions.test_my_bids import close_now, publish
from tests.listings.test_drafts import add_photo, seller_for
from tests.payments.test_payment import GOOD_CARD, pay, stand_in
from tests.support.accounts import add_user
from tests.support.rows import every_row

pytestmark = pytest.mark.anyio

__all__ = ["stand_in"]

PATH = "/api/admin/accounts"
REASON = "Listed items of unknown origin twice."
NO_REASON = "Give a reason of up to 500 characters."
SUSPENDED = {"code": "account_suspended", "message": "Your account is suspended."}


@pytest.fixture
async def dana(db: AsyncSession) -> User:
    return await add_admin(db)


@pytest.fixture
async def admin(db: AsyncSession, dana: User) -> dict[str, str]:
    return await browser(db, dana)


async def act(
    client: AsyncClient,
    headers: dict[str, str],
    account_id: int,
    what: str = "suspend",
    reason: object = REASON,
) -> Response:
    return await client.post(
        f"{PATH}/{account_id}/{what}", json={"reason": reason}, headers=headers
    )


async def done(
    client: AsyncClient,
    headers: dict[str, str],
    account_id: int,
    what: str = "suspend",
) -> dict[str, Any]:
    response = await act(client, headers, account_id, what)
    assert response.status_code == 200, response.text
    answer: dict[str, Any] = response.json()
    return answer


async def find(
    client: AsyncClient, headers: dict[str, str], search: str
) -> list[dict[str, Any]]:
    response = await client.post(
        f"{PATH}/search", json={"search": search}, headers=headers
    )
    assert response.status_code == 200, response.text
    found: list[dict[str, Any]] = response.json()["accounts"]
    return found


async def lines(db: AsyncSession, action: str | None = None) -> list[AdminAction]:
    await db.commit()
    query = select(AdminAction).order_by(AdminAction.id)
    if action:
        query = query.where(AdminAction.action == action)
    return list(await db.scalars(query))


async def publish_for(
    client: AsyncClient,
    db: AsyncSession,
    user: User,
    starts_in: timedelta | None = None,
) -> int:
    """Publishes a Leica as the sell page does, Live or Scheduled. Gives its auction's ID."""
    seller = await seller_for(client, db, user)
    await seller.start()
    await add_photo(db, seller.draft, 1)
    # Read without ending the transaction, which would make the test's rows unreadable.
    clock = await db.scalar(select(func.clock_timestamp()))
    start = (clock + starts_in).isoformat() if starts_in else None
    assert (await seller.save(starts_at=start)).status_code == 200
    published = await client.post(f"{seller.path}/publish", headers=seller.headers)
    assert published.status_code == 200, published.text
    await db.commit()
    auction_id = await db.scalar(
        select(Auction.id).where(Auction.listing_id == seller.draft)
    )
    assert auction_id
    return auction_id


async def status_of(db: AsyncSession, auction_id: int) -> str:
    await db.commit()
    found = await db.scalar(select(Auction.status).where(Auction.id == auction_id))
    assert found
    return found


def assert_suspended(response: Response) -> None:
    assert response.status_code == 403, response.text
    assert {k: response.json()[k] for k in SUSPENDED} == SUSPENDED


# Suspending


async def test_a_seller_is_suspended_their_live_lot_stays_and_their_scheduled_one_is_cancelled(
    client: AsyncClient, db: AsyncSession, dana: User, admin: dict[str, str]
) -> None:
    theo = await add_user(db, "Theo Lind")
    live = await publish_for(client, db, theo)
    scheduled = await publish_for(client, db, theo, timedelta(hours=2))
    assert await status_of(db, scheduled) == "scheduled"

    answer = await done(client, admin, theo.id)

    assert answer == {
        "id": theo.id,
        "display_name": "Theo Lind",
        "email": "theo.lind@example.com",
        "is_suspended": True,
    }
    assert await status_of(db, live) == "live"
    assert await status_of(db, scheduled) == "cancelled"
    (line,) = await lines(db)
    assert (line.action, line.admin_id, line.user_id, line.reason) == (
        "suspend",
        dana.id,
        theo.id,
        REASON,
    )
    # The public log says who cancelled it, never why.
    last = await db.scalar(
        select(LogEntry)
        .where(LogEntry.auction_id == scheduled)
        .order_by(LogEntry.sequence.desc())
        .limit(1)
    )
    assert last is not None
    assert last.kind == "cancelled"
    assert last.data["by"] == "admin"
    assert REASON not in str(last.data)
    # The admin log shows it with the account's name.
    log = await client.get("/api/admin/log", headers=admin)
    assert log.status_code == 200, log.text
    entry = log.json()["entries"][0]
    assert (entry["action"], entry["account_name"], entry["reason"]) == (
        "suspend",
        "Theo Lind",
        REASON,
    )


async def test_the_suspended_person_cannot_bid_sell_or_rate_and_their_accepted_bid_stands(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    theo = await add_user(db, "Theo Lind")
    priya_user = await add_user(db, "Priya Raman")
    lot = await publish_for(client, db, theo)
    priya = await bidder_for(client, db, priya_user)
    await priya.accepted(lot, 250_000)
    order = await sale(db, theo, priya_user, "paid")

    await done(client, admin, priya_user.id)

    await db.commit()
    before = await every_row(db)
    assert_suspended(await priya.bid(lot, 300_000))
    assert_suspended(await client.post("/api/listing-drafts", headers=priya.headers))
    assert_suspended(
        await client.post(
            f"/api/orders/{order.id}/rating", json={"stars": 5}, headers=priya.headers
        )
    )
    assert await every_row(db) == before
    # She can still sign in, and her bid stands.
    session = await client.get("/api/session", headers=priya.headers)
    assert session.status_code == 200, session.text
    assert session.json()["is_suspended"] is True
    mine = await client.get("/api/my-bids", headers=priya.headers)
    assert mine.status_code == 200, mine.text
    assert len(mine.json()["bids"]) == 1


async def test_a_suspended_leader_wins_when_the_auction_closes_and_can_pay(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    stand_in: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(get_settings(), "local_services_url", stand_in)
    theo = await add_user(db, "Theo Lind")
    ines_user, priya_user = (
        await add_user(db, "Ines Okafor"),
        await add_user(db, "Priya Raman"),
    )
    auction = await publish(db, theo, 3254)
    ines = await bidder_for(client, db, ines_user)
    priya = await bidder_for(client, db, priya_user)
    await ines.accepted(auction.id, 770_00)
    await priya.accepted(auction.id, 790_00)

    await done(client, admin, priya_user.id)
    await close_now(db, auction)

    order = await db.scalar(select(Order).where(Order.auction_id == auction.id))
    assert order is not None
    assert order.buyer_id == priya_user.id
    started = await client.post(
        f"/api/orders/{order.id}/payment", headers=priya.headers
    )
    assert started.status_code == 200, started.text
    assert (await pay(started.json()["url"], GOOD_CARD)).status_code == 303
    checked = await client.post(
        f"/api/orders/{order.id}/payment/check", headers=priya.headers
    )
    assert checked.status_code == 200, checked.text
    assert checked.json()["state"] == "paid"


async def test_a_bid_waiting_for_the_accounts_lock_when_it_is_suspended_is_refused(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    """BUG-85: the bid passes the first check, then waits while the suspension holds the account,
    and must be checked again once it gets the lock."""
    theo = await add_user(db, "Theo Lind")
    other = await publish_for(client, db, await add_user(db, "Sam Okafor"))
    scheduled = await publish_for(client, db, theo, timedelta(hours=2))
    seller = await bidder_for(client, db, theo)
    # The suspension waits for this, after it has taken Theo's account.
    await db.execute(
        select(Auction.id).where(Auction.id == scheduled).with_for_update()
    )
    suspending = asyncio.create_task(act(client, admin, theo.id))
    await asyncio.sleep(0.5)
    bidding = asyncio.create_task(seller.bid(other, 250_000))
    await asyncio.sleep(0.5)
    assert not suspending.done()
    assert not bidding.done()
    await db.commit()

    assert (await suspending).status_code == 200
    assert_suspended(await bidding)
    await db.commit()
    count = await db.scalar(select(Auction.bid_count).where(Auction.id == other))
    assert count == 0


# Restoring


async def test_restore_lets_them_bid_again_and_the_cancelled_listing_stays_cancelled(
    client: AsyncClient, db: AsyncSession, dana: User, admin: dict[str, str]
) -> None:
    theo = await add_user(db, "Theo Lind")
    scheduled = await publish_for(client, db, theo, timedelta(hours=2))
    lot = await publish_for(client, db, await add_user(db, "Sam Okafor"))
    seller = await bidder_for(client, db, theo)
    await done(client, admin, theo.id)
    assert_suspended(await seller.bid(lot, 250_000))

    answer = await done(client, admin, theo.id, "restore")

    assert answer["is_suspended"] is False
    assert (await seller.bid(lot, 250_000)).status_code == 201
    assert await status_of(db, scheduled) == "cancelled"
    assert [(line.action, line.user_id) for line in await lines(db)] == [
        ("suspend", theo.id),
        ("restore", theo.id),
    ]


async def test_restoring_an_active_account_or_twice_writes_one_entry(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    theo = await add_user(db, "Theo Lind")
    await done(client, admin, theo.id, "restore")
    assert await lines(db) == []
    await done(client, admin, theo.id)
    for _ in range(2):
        assert (await done(client, admin, theo.id, "restore"))["is_suspended"] is False
    assert len(await lines(db, "restore")) == 1


# Refusals


async def test_a_suspended_admin_cannot_invite(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    ines = await add_admin(db, "Ines Okafor")
    as_ines = await browser(db, ines)
    await done(client, admin, ines.id)
    await db.commit()
    before = await every_row(db)

    response = await client.post(
        "/api/admin/invites", json={"email": "marcus@example.com"}, headers=as_ines
    )

    assert_suspended(response)
    assert await every_row(db) == before


async def test_an_admin_cannot_suspend_themselves(
    client: AsyncClient, db: AsyncSession, dana: User, admin: dict[str, str]
) -> None:
    await db.commit()
    before = await every_row(db)

    response = await act(client, admin, dana.id)

    assert response.status_code == 403, response.text
    assert response.json() == {
        "code": "own_account",
        "message": "You can't suspend your own account.",
    }
    assert await every_row(db) == before


@pytest.mark.parametrize("what", ["suspend", "restore"])
@pytest.mark.parametrize("reason", ["", "   ", "x" * 501, None])
async def test_no_reason_or_one_too_long_is_refused_and_nothing_changes(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    what: str,
    reason: object,
) -> None:
    theo = await add_user(db, "Theo Lind")
    if what == "restore":
        await done(client, admin, theo.id)
    await db.commit()
    before = await every_row(db)

    response = await act(client, admin, theo.id, what, reason)

    assert response.status_code == 422, response.text
    assert response.json()["fields"] == {"reason": NO_REASON}
    assert await every_row(db) == before


async def test_500_characters_is_enough(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    theo = await add_user(db, "Theo Lind")
    response = await act(client, admin, theo.id, reason="x" * 500)
    assert response.status_code == 200, response.text
    (line,) = await lines(db)
    assert line.reason == "x" * 500


async def test_suspending_twice_writes_one_entry_even_at_the_same_moment(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    theo = await add_user(db, "Theo Lind")
    first, second = await asyncio.gather(
        act(client, admin, theo.id), act(client, admin, theo.id, reason="Again.")
    )
    third = await act(client, admin, theo.id, reason="A third.")
    for response in (first, second, third):
        assert response.status_code == 200, response.text
        assert response.json()["is_suspended"] is True
    assert len(await lines(db, "suspend")) == 1


@pytest.mark.parametrize("what", ["suspend", "restore"])
async def test_an_unknown_or_deleted_account_is_not_found(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str], what: str
) -> None:
    gone = User(deleted_at=func.now())
    db.add(gone)
    await db.commit()
    for account_id in (gone.id, gone.id + 1000):
        response = await act(client, admin, account_id, what)
        assert response.status_code == 404, response.text
        assert response.json() == {
            "code": "account_not_found",
            "message": "That account isn't there.",
        }
    assert await lines(db) == []


async def test_an_ordinary_account_or_a_visitor_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lind")
    ordinary = await browser(db, await add_user(db, "Priya Raman"))
    await db.commit()
    before = await every_row(db)

    for what in ("suspend", "restore"):
        response = await act(client, ordinary, theo.id, what)
        assert response.status_code == 403, response.text
        assert response.json()["code"] == "not_admin"
    searched = await client.post(
        f"{PATH}/search", json={"search": "theo"}, headers=ordinary
    )
    assert searched.status_code == 403, searched.text
    assert searched.json()["code"] == "not_admin"
    origin = {"Origin": ordinary["Origin"]}
    visitor = await client.post(
        f"{PATH}/{theo.id}/suspend", json={"reason": REASON}, headers=origin
    )
    assert visitor.status_code == 401, visitor.text
    assert await every_row(db) == before


# Finding


async def test_search_by_part_of_a_name_by_email_or_with_no_match(
    client: AsyncClient, db: AsyncSession, dana: User, admin: dict[str, str]
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    maxi = await add_user(db, "Maximiliana Featherstonehaugh")
    harbor = await add_user(db, "Harbor Clockworks")
    db.add(User(deleted_at=func.now()))
    await db.commit()
    await done(client, admin, harbor.id)

    assert [a["id"] for a in await find(client, admin, "lindq")] == [theo.id]
    assert [a["id"] for a in await find(client, admin, "FEATHER")] == [maxi.id]
    by_email = await find(client, admin, "Harbor.Clockworks@example.com")
    assert by_email == [
        {
            "id": harbor.id,
            "display_name": "Harbor Clockworks",
            "email": "harbor.clockworks@example.com",
            "is_suspended": True,
        }
    ]
    assert await find(client, admin, "nobody-here") == []
    # A % or _ is a letter like any other.
    assert await find(client, admin, "%") == []
    # No search lists every account but the deleted one, by name.
    everyone = await find(client, admin, "")
    assert [a["display_name"] for a in everyone] == [
        "Dana Whitfield",
        "Harbor Clockworks",
        "Maximiliana Featherstonehaugh",
        "Theo Lindqvist",
    ]


def test_the_search_term_goes_in_the_body_never_the_address() -> None:
    """Sentry records every address, so a name or an email is never in one (rules/fastapi.md
    rule 23)."""
    operation = app.openapi()["paths"][f"{PATH}/search"]
    assert list(operation) == ["post"]
    assert "parameters" not in operation["post"]
    assert "requestBody" in operation["post"]


async def test_a_long_list_comes_24_a_page(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    for number in range(30):
        await add_user(db, f"Bidder {number:02}")
    first = await client.post(
        f"{PATH}/search", json={"search": "bidder"}, headers=admin
    )
    second = await client.post(
        f"{PATH}/search", json={"search": "bidder", "page": 2}, headers=admin
    )
    assert first.status_code == second.status_code == 200
    assert (first.json()["page"], first.json()["pages"]) == (1, 2)
    assert len(first.json()["accounts"]) == 24
    assert [a["display_name"] for a in second.json()["accounts"]] == [
        f"Bidder {number:02}" for number in range(24, 30)
    ]


async def test_the_suspension_is_kept_with_the_listing_rows_untouched(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    """Only the auction is cancelled: the listing keeps its status as published."""
    theo = await add_user(db, "Theo Lind")
    scheduled = await publish_for(client, db, theo, timedelta(hours=2))
    await done(client, admin, theo.id)
    await db.commit()
    status = await db.scalar(
        select(Listing.status)
        .join(Auction, Auction.listing_id == Listing.id)
        .where(Auction.id == scheduled)
    )
    assert status == "published"
    suspended = await db.scalar(select(User.suspended_at).where(User.id == theo.id))
    assert suspended is not None
