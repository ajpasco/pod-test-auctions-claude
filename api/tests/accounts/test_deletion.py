"""Deleting an account (REQ-15 AC2 to AC4, REQ-11 AC3; docs/mockup.html#b-settings, #b-delete,
#b-delete-blocked)."""

import asyncio
import os
from datetime import timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.accounts import csrf, deletion
from app.accounts.errors import AccountUnsettled, NotSignedIn
from app.accounts.passwords import hash_password
from app.auctions import bidding, scheduling
from app.auctions.errors import AuctionCancelled
from app.db.engine import make_engine, make_sessions
from app.db.models import (
    AdminAction,
    Auction,
    AuctionBidder,
    Base,
    Listing,
    ListingPhoto,
    LogEntry,
    Notification,
    Order,
    RateLimit,
    Rating,
    User,
    Watch,
)
from app.log import checks
from app.settings import get_settings
from tests.accounts.test_sign_up import add_invite, join
from tests.auctions.test_my_bids import bid, close_now, publish
from tests.notify.conftest import Postmark
from tests.support.accounts import add_user, sign_in
from tests.support.rows import every_row
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

ORIGIN = {"Origin": f"http://{os.environ['APP_HOST']}"}
PATH = "/api/account/delete"
PASSWORD = "correct horse battery"
WRONG = "That password isn't right."
DELETED = "Deleted user"


async def person(db: AsyncSession, name: str, email: str | None = None) -> User:
    """An account with PASSWORD."""
    user = await add_user(db, name)
    user.password_hash = await asyncio.to_thread(hash_password, PASSWORD)
    if email:
        user.email = email
    await db.commit()
    return user


async def device(db: AsyncSession, user: User) -> dict[str, str]:
    """The headers of one signed-in browser, CSRF token and all."""
    session = await sign_in(db, user)
    token = session["Cookie"].partition("=")[2]
    return ORIGIN | session | {"X-CSRF-Token": csrf.token_for(token)}


async def delete(
    client: AsyncClient, headers: dict[str, str], password: str = PASSWORD
) -> Response:
    client.cookies.clear()
    return await client.post(PATH, json={"password": password}, headers=headers)


async def signed_in(client: AsyncClient, headers: dict[str, str]) -> bool:
    client.cookies.clear()
    response = await client.get("/api/session", headers=headers)
    assert response.status_code in (200, 401), response.text
    return response.status_code == 200


async def publish_later(db: AsyncSession, seller: User, number: int) -> Auction:
    """A published lot that opens tomorrow."""
    tomorrow = await db.scalar(select(func.now() + timedelta(days=1)))
    listing = Listing(
        seller_id=seller.id,
        lot_number=number,
        title=f"Lot {number}",
        description="A test lot.",
        category="Cameras",
        location="Minneapolis, MN",
        starting_price_cents=100_00,
        length_days=3,
        starts_at=tomorrow,
        status="published",
        published_at=func.now(),
    )
    db.add(listing)
    await db.flush()
    db.add(
        ListingPhoto(
            listing_id=listing.id,
            position=1,
            upload_key=f"uploads/{number}",
            small_key=f"photos/{number}/400.webp",
            medium_key=f"photos/{number}/800.webp",
            large_key=f"photos/{number}/1600.webp",
            checked_at=func.now(),
        )
    )
    auction = await scheduling.schedule(db, listing)
    await db.commit()
    return auction


async def order_of(db: AsyncSession, auction: Auction) -> Order:
    await db.rollback()
    found = await db.scalar(select(Order).where(Order.auction_id == auction.id))
    assert found is not None
    return found


async def pay(db: AsyncSession, auction: Auction) -> Order:
    order = await order_of(db, auction)
    await db.execute(
        update(Order)
        .where(Order.id == order.id)
        .values(status="paid", paid_at=func.now())
    )
    await db.commit()
    return await order_of(db, auction)


async def sold(
    db: AsyncSession, seller: User, buyer: User, number: int, *, paid: bool = True
) -> Auction:
    """The seller's lot, won by the buyer at $100, its order paid unless asked otherwise."""
    auction = await publish(db, seller, number)
    await bid(db, auction, buyer, 100_00)
    await close_now(db, auction)
    if paid:
        await pay(db, auction)
    return auction


async def saved_log(client: AsyncClient, auction: Auction) -> Response:
    response = await client.get(f"/api/auctions/{auction.id}/log/file")
    assert response.status_code == 200, response.text
    return response


async def unchanged_but_one_try(
    db: AsyncSession, before: dict[str, list[tuple[object, ...]]]
) -> None:
    """Every row is as before, but for the one wrong sign-in try a wrong password adds (BUG-243)."""
    after = await every_row(db)
    added = [row for row in after["rate_limits"] if row not in before["rate_limits"]]
    assert len(added) == 1 and str(added[0][0]).startswith("sign-in:")
    after["rate_limits"].remove(added[0])
    assert after == before


async def user_row(db: AsyncSession, user_id: int) -> User:
    await db.rollback()
    return await db.get_one(User, user_id, populate_existing=True)


async def test_a_settled_account_is_signed_out_on_two_devices_and_its_email_can_join_again(
    client: AsyncClient, db: AsyncSession
) -> None:
    marcus = await person(db, "Marcus Oyelaran", "marcus@example.com")
    theo = await person(db, "Theo Lind")
    # Settled: a lot bought and paid for, and one sold and paid for.
    await sold(db, theo, marcus, 3001)
    await sold(db, marcus, theo, 3002)
    phone, laptop = await device(db, marcus), await device(db, marcus)
    assert await signed_in(client, phone) and await signed_in(client, laptop)

    response = await delete(client, laptop)
    assert response.status_code == 204, response.text
    (header,) = response.headers.get_list("set-cookie")
    assert header.startswith('lotline_session=""') or "Max-Age=0" in header
    assert not await signed_in(client, phone)
    assert not await signed_in(client, laptop)

    gone = await user_row(db, marcus.id)
    assert (gone.email, gone.display_name, gone.password_hash) == (None, None, None)
    assert gone.deleted_at is not None
    # The address can be invited, and join, again.
    await add_invite(db)
    assert (await join(client)).status_code == 204
    signed_up = await db.scalar(
        select(User).where(func.lower(User.email) == "marcus@example.com")
    )
    assert signed_up is not None and signed_up.id != marcus.id
    assert signed_up.display_name == "Marcus Oyelaran"


async def test_a_wrong_password_is_refused_and_nothing_is_deleted(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await person(db, "Priya Raman")
    await publish(db, priya, 3010)
    headers = await device(db, priya)
    before = await every_row(db)

    response = await delete(client, headers, "not the password")
    assert response.status_code == 422
    assert response.json() == {
        "code": "wrong_password",
        "message": WRONG,
        "fields": {"password": WRONG},
    }
    await unchanged_but_one_try(db, before)
    assert await signed_in(client, headers)


async def test_a_live_bid_a_listing_with_bids_and_orders_to_settle_are_each_named_with_their_count(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await person(db, "Priya Raman")
    theo, ines = await person(db, "Theo Lind"), await person(db, "Ines Okafor")
    # Two live lots she has bid on, one of them twice.
    first, second = await publish(db, theo, 3020), await publish(db, theo, 3021)
    await bid(db, first, priya, 150_00)
    await bid(db, first, priya, 200_00)
    await bid(db, second, priya, 150_00)
    # Her own live lot, with a bid.
    own = await publish(db, priya, 3022)
    await bid(db, own, ines, 120_00)
    # A lot she won and has not paid for, and one she sold that Ines has not paid for.
    await sold(db, theo, priya, 3023, paid=False)
    await sold(db, priya, ines, 3024, paid=False)
    headers = await device(db, priya)
    before = await every_row(db)

    response = await delete(client, headers)
    assert response.status_code == 409
    assert response.json() == {
        "code": "account_unsettled",
        "message": (
            "You have 2 bids in live auctions, 1 listing with bids, 1 order to pay and"
            " 1 sale awaiting payment. Come back when they're settled."
        ),
    }
    assert await every_row(db) == before
    assert await signed_in(client, headers)


@pytest.mark.parametrize(
    ("what", "message"),
    [
        ("bid", "You have 1 bid in a live auction. Come back when they're settled."),
        ("listing", "You have 1 listing with bids. Come back when they're settled."),
        ("order", "You have 1 order to pay. Come back when they're settled."),
        ("sale", "You have 1 sale awaiting payment. Come back when they're settled."),
    ],
)
async def test_each_reason_alone_refuses(
    client: AsyncClient, db: AsyncSession, what: str, message: str
) -> None:
    priya = await person(db, "Priya Raman")
    theo = await person(db, "Theo Lind")
    if what == "bid":
        await bid(db, await publish(db, theo, 3030), priya, 150_00)
    elif what == "listing":
        await bid(db, await publish(db, priya, 3030), theo, 150_00)
    elif what == "order":
        await sold(db, theo, priya, 3030, paid=False)
    else:
        await sold(db, priya, theo, 3030, paid=False)

    response = await delete(client, await device(db, priya))
    assert response.status_code == 409
    assert response.json()["message"] == message


async def test_a_lot_whose_end_has_passed_but_is_not_yet_closed_still_counts_as_live(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya, theo = await person(db, "Priya Raman"), await person(db, "Theo Lind")
    lot = await publish(db, theo, 3035)
    await bid(db, lot, priya, 150_00)
    await db.execute(
        update(Auction)
        .where(Auction.id == lot.id)
        .values(ends_at=func.now() - timedelta(seconds=5))
    )
    await db.commit()
    response = await delete(client, await device(db, priya))
    assert response.status_code == 409


async def test_scheduled_listings_and_live_ones_with_no_bids_are_cancelled_with_log_entries(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await person(db, "Theo Lind")
    later = await publish_later(db, theo, 3040)
    live = await publish(db, theo, 3041)

    response = await delete(client, await device(db, theo))
    assert response.status_code == 204, response.text
    await db.rollback()
    for auction in (later, live):
        found = await db.get_one(Auction, auction.id, populate_existing=True)
        assert found.status == "cancelled"
        last = await db.scalar(
            select(LogEntry)
            .where(LogEntry.auction_id == auction.id)
            .order_by(LogEntry.sequence.desc())
            .limit(1)
        )
        assert last is not None
        assert last.kind == "cancelled"
        assert last.data["by"] == "seller"


async def test_a_bid_on_their_listing_at_the_same_moment_is_refused_or_refuses_the_deletion(
    db: AsyncSession,
) -> None:
    engine = make_engine(get_settings().database_url.get_secret_value())
    sessions = make_sessions(engine)
    try:
        for round_number in range(6):
            theo = await person(db, f"Theo Lind {round_number}")
            ines = await person(db, f"Ines Okafor {round_number}")
            lot = await publish(db, theo, 3050 + round_number)

            async def bid_now(ines_id: int = ines.id, auction_id: int = lot.id) -> str:
                async with sessions() as session:
                    try:
                        await bidding.place(
                            session, auction_id, ines_id, 150_00, uuid4()
                        )
                        await session.commit()
                    except AuctionCancelled:
                        return "refused"
                    return "accepted"

            async def delete_now(theo_id: int = theo.id) -> str:
                async with sessions() as session:
                    user = await session.get_one(User, theo_id)
                    try:
                        await deletion.delete_account(session, user, PASSWORD)
                    except AccountUnsettled:
                        return "refused"
                    return "deleted"

            bid_said, delete_said = await asyncio.gather(bid_now(), delete_now())
            await db.rollback()
            auction = await db.get_one(Auction, lot.id, populate_existing=True)
            account = await db.get_one(User, theo.id, populate_existing=True)
            assert (bid_said, delete_said) in (
                ("accepted", "refused"),
                ("refused", "deleted"),
            )
            if delete_said == "deleted":
                assert (auction.status, auction.bid_count) == ("cancelled", 0)
                assert account.deleted_at is not None
            else:
                assert (auction.status, auction.bid_count) == ("live", 1)
                assert account.deleted_at is None
    finally:
        await engine.dispose()


async def test_an_auction_they_won_still_passes_every_check(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya, theo = await person(db, "Priya Raman"), await person(db, "Theo Lind")
    ines = await person(db, "Ines Okafor")
    auction = await publish(db, theo, 3060)
    await bid(db, auction, ines, 150_00)
    await bid(db, auction, priya, 300_00)
    await close_now(db, auction)
    await pay(db, auction)
    before = (await saved_log(client, auction)).json()
    assert checks.check(before).passed

    assert (await delete(client, await device(db, priya))).status_code == 204
    after = (await saved_log(client, auction)).json()
    assert checks.check(after).passed
    assert after["entries"] == before["entries"]
    assert after["winner"] == before["winner"]


async def test_no_table_or_saved_log_holds_their_email_or_name_and_no_bidder_link_is_left(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await person(db, "Priya Raman", "priya.raman@example.com")
    theo, ines = await person(db, "Theo Lind"), await person(db, "Ines Okafor")
    won = await sold(db, theo, priya, 3070)
    lost = await publish(db, theo, 3071)
    await bid(db, lost, priya, 150_00)
    await bid(db, lost, ines, 300_00)
    await close_now(db, lost)
    await pay(db, lost)
    await sold(db, priya, ines, 3072)
    db.add(Watch(user_id=priya.id, auction_id=lost.id))
    await db.commit()
    # A wrong sign-in try leaves a hash of her email.
    await client.post(
        "/api/auth/sign-in",
        json={"email": "priya.raman@example.com", "password": "not it at all"},
        headers=ORIGIN,
    )

    assert (await delete(client, await device(db, priya))).status_code == 204
    rows = str(await every_row(db)).lower()
    for secret in ("priya", "raman"):
        assert secret not in rows
    for auction in (won, lost):
        text = (await saved_log(client, auction)).text.lower()
        assert "priya" not in text and "raman" not in text
    linked = await db.scalar(
        select(func.count())
        .select_from(AuctionBidder)
        .where(AuctionBidder.user_id == priya.id)
    )
    assert linked == 0
    # Nor the hash of her email that a wrong sign-in try leaves.
    keys = (await db.scalars(select(RateLimit.key))).all()
    assert not [key for key in keys if key.startswith("sign-in:")]


# Rows that may still name the old ID: none of them ties a bidder number to the account. Their
# listings and the ratings they received as a seller show "Deleted user" (seller number 0 is
# public). The admin log is append-only and admins alone read it.
MAY_POINT = {
    ("listings", "seller_id"),
    ("ratings", "rated_id"),
    ("ratings", "removed_by_id"),
    ("admin_actions", "admin_id"),
    ("admin_actions", "user_id"),
    ("invites", "new_user_id"),
}


async def test_nothing_joins_their_old_id_to_a_bidder_number(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya, theo = await person(db, "Priya Raman"), await person(db, "Theo Lind")
    ines = await person(db, "Ines Okafor")
    admin = await person(db, "Dana Whitfield")
    admin.is_admin = True
    await db.commit()
    won = await sold(db, theo, priya, 3080)
    lost = await publish(db, theo, 3081)
    await bid(db, lost, priya, 150_00)
    await bid(db, lost, ines, 300_00)
    await close_now(db, lost)
    await pay(db, lost)
    sale = await sold(db, priya, ines, 3082)
    order = await order_of(db, won)
    db.add(Rating(order_id=order.id, rater_id=priya.id, rated_id=theo.id, stars=5))
    received = await order_of(db, sale)
    db.add(Rating(order_id=received.id, rater_id=ines.id, rated_id=priya.id, stars=4))
    db.add(Watch(user_id=priya.id, auction_id=lost.id))
    db.add(
        AdminAction(
            admin_id=admin.id, action="suspend", user_id=priya.id, reason="Spam."
        )
    )
    await db.commit()
    old_id = priya.id

    assert (await delete(client, await device(db, priya))).status_code == 204
    await db.rollback()
    # Directly: every column that points to an account.
    for table in Base.metadata.sorted_tables:
        for column in table.columns:
            if not any(key.column.table.name == "users" for key in column.foreign_keys):
                continue
            if (table.name, column.name) in MAY_POINT:
                continue
            found = await db.scalar(
                select(func.count()).select_from(table).where(column == old_id)
            )
            assert found == 0, f"{table.name}.{column.name}"
    # Through orders, ratings and notices: none reaches one of the auctions she bid in.
    for auction in (won, lost):
        orders = await db.scalar(
            select(func.count())
            .select_from(Order)
            .where(
                Order.auction_id == auction.id,
                (Order.buyer_id == old_id) | (Order.seller_id == old_id),
            )
        )
        ratings = await db.scalar(
            select(func.count())
            .select_from(Rating)
            .join(Order, Order.id == Rating.order_id)
            .where(Order.auction_id == auction.id, Rating.rater_id == old_id)
        )
        assert (orders, ratings) == (0, 0)
    notices = await db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.user_id == old_id)
    )
    assert notices == 0


async def test_orders_they_won_or_sold_keep_their_amounts_and_point_to_one_shared_deleted_user(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya, theo = await person(db, "Priya Raman"), await person(db, "Theo Lind")
    marcus = await person(db, "Marcus Oyelaran")
    ids = {"priya": priya.id, "theo": theo.id, "marcus": marcus.id}
    bought = await sold(db, theo, priya, 3090)
    sale = await sold(db, priya, theo, 3091)
    other = await sold(db, theo, marcus, 3092)
    auctions = {"bought": bought.id, "sale": sale.id, "other": other.id}

    async def orders() -> dict[str, tuple[int, int, int, int, int, int, str]]:
        await db.rollback()
        found = await db.execute(
            select(
                Order.auction_id,
                Order.id,
                Order.buyer_id,
                Order.seller_id,
                Order.final_price_cents,
                Order.fee_cents,
                Order.seller_amount_cents,
                Order.status,
            )
        )
        by_auction = {row[0]: tuple(row[1:]) for row in found}
        return {name: by_auction[id_] for name, id_ in auctions.items()}  # type: ignore[misc]

    before = await orders()
    headers = {
        name: await device(db, user)
        for name, user in (("priya", priya), ("marcus", marcus))
    }
    assert (await delete(client, headers["priya"])).status_code == 204
    assert (await delete(client, headers["marcus"])).status_code == 204
    after = await orders()
    for name, was in before.items():
        # The price, fee, seller amount and status are as they were.
        assert after[name][3:] == was[3:]
        assert after[name][0] == was[0]
    shared = after["bought"][1]
    assert shared not in ids.values()
    assert after["sale"][2] == shared
    assert after["other"][1] == shared
    assert after["bought"][2] == ids["theo"]
    assert after["sale"][1] == ids["theo"]
    placeholder = await user_row(db, shared)
    assert placeholder.deleted_at is not None
    assert (placeholder.email, placeholder.display_name) == (None, None)
    # Theo still opens both his orders, and sees who bought and sold as "Deleted user".
    theo_headers = await device(db, await user_row(db, ids["theo"]))
    # Theo bought nothing from himself: he sold "bought" and bought "sale".
    for name, side in (("bought", "buyer_name"), ("sale", "seller_name")):
        response = await client.get(
            f"/api/orders/{after[name][0]}", headers=theo_headers
        )
        assert response.status_code == 200, response.text
        assert response.json()[side] == DELETED


async def test_their_old_lot_and_admin_entries_say_deleted_user_and_their_rating_names_no_one(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya, theo = await person(db, "Priya Raman"), await person(db, "Theo Lind")
    admin = await person(db, "Dana Whitfield")
    admin.is_admin = True
    await db.commit()
    await sold(db, priya, theo, 3100)
    bought = await sold(db, theo, priya, 3101)
    rating = Rating(
        order_id=(await order_of(db, bought)).id,
        rater_id=priya.id,
        rated_id=theo.id,
        stars=2,
        comment="Slow to ship.",
    )
    db.add(rating)
    await db.flush()
    db.add(
        AdminAction(
            admin_id=admin.id, action="suspend", user_id=priya.id, reason="Spam."
        )
    )
    db.add(
        AdminAction(
            admin_id=admin.id,
            action="remove_rating",
            rating_id=rating.id,
            reason="Rude.",
        )
    )
    await db.commit()

    assert (await delete(client, await device(db, priya))).status_code == 204
    client.cookies.clear()
    shown = await client.get("/api/lots/3100")
    assert shown.status_code == 200, shown.text
    assert shown.json()["seller_name"] == DELETED
    assert shown.json()["seller_id"] is None

    log = await client.get("/api/admin/log", headers=await device(db, admin))
    assert log.status_code == 200, log.text
    names = {each["action"]: each["account_name"] for each in log.json()["entries"]}
    assert names == {"suspend": DELETED, "remove_rating": DELETED}
    assert "priya" not in log.text.lower()

    await db.rollback()
    kept = await db.get_one(Rating, rating.id, populate_existing=True)
    assert kept.rater_id is None
    assert (kept.stars, kept.comment) == (2, "Slow to ship.")
    profile = await client.get(f"/api/profiles/{theo.id}")
    assert profile.status_code == 200, profile.text
    assert "priya" not in profile.text.lower()


async def test_an_email_still_waiting_to_be_sent_to_them_is_never_sent(
    client: AsyncClient,
    db: AsyncSession,
    postmark: Postmark,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    priya = await person(db, "Priya Raman", "priya.raman@example.com")
    theo, ines = await person(db, "Theo Lind"), await person(db, "Ines Okafor")
    lot = await publish(db, theo, 3110)
    await bid(db, lot, priya, 150_00)
    await bid(db, lot, ines, 300_00)
    # The close writes her "lost" email, which has not gone out yet.
    await close_now(db, lot)
    await pay(db, lot)
    waiting = await db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(Notification.user_id == priya.id, Notification.sent_at.is_(None))
    )
    assert waiting

    assert (await delete(client, await device(db, priya))).status_code == 204
    await run_tasks(sessions, sweep=True)
    assert not [
        message for message in postmark.messages if "priya" in message["To"].lower()
    ]


async def test_another_account_or_a_visitor_cannot_delete_it(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya, theo = await person(db, "Priya Raman"), await person(db, "Theo Lind")
    priya_id = priya.id
    priya_headers = await device(db, priya)
    theo_headers = await device(db, theo)
    before = await every_row(db)

    # Theo knows nothing but his own session; Priya's password does not delete his account.
    with_priyas_password = await delete(client, theo_headers, PASSWORD + " not")
    assert with_priyas_password.status_code == 422
    client.cookies.clear()
    visitor = await client.post(PATH, json={"password": PASSWORD}, headers=ORIGIN)
    assert visitor.status_code == 401
    elsewhere = await delete(client, priya_headers | {"Origin": "https://evil.example"})
    assert elsewhere.status_code == 403
    no_token = await delete(client, priya_headers | {"X-CSRF-Token": "wrong"})
    assert no_token.status_code == 403
    await unchanged_but_one_try(db, before)

    # Theo's own password deletes Theo, never Priya.
    assert (await delete(client, theo_headers)).status_code == 204
    assert (await user_row(db, priya_id)).deleted_at is None
    assert await signed_in(client, priya_headers)


async def test_a_lot_two_deleted_accounts_bid_on_opens_for_a_visitor(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya, theo = await person(db, "Priya Raman"), await person(db, "Theo Lind")
    ines = await person(db, "Ines Okafor")
    lot = await publish(db, theo, 3120)
    await bid(db, lot, priya, 150_00)
    await bid(db, lot, ines, 300_00)
    await close_now(db, lot)
    await pay(db, lot)

    for who in (priya, ines):
        assert (await delete(client, await device(db, who))).status_code == 204
    client.cookies.clear()
    shown = await client.get("/api/lots/3120")
    assert shown.status_code == 200, shown.text
    assert shown.json()["bid_count"] == 2


async def test_a_deleted_account_cannot_sign_in(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await person(db, "Priya Raman", "priya.raman@example.com")
    assert (await delete(client, await device(db, priya))).status_code == 204
    client.cookies.clear()
    response = await client.post(
        "/api/auth/sign-in",
        json={"email": "priya.raman@example.com", "password": PASSWORD},
        headers=ORIGIN,
    )
    assert response.status_code == 401


async def test_a_bid_of_their_own_that_waited_for_the_deletion_is_refused(
    db: AsyncSession,
) -> None:
    priya, theo = await person(db, "Priya Raman"), await person(db, "Theo Lind")
    lot = await publish(db, theo, 3130)
    priya_id = priya.id
    engine = make_engine(get_settings().database_url.get_secret_value())
    sessions = make_sessions(engine)
    try:
        async with sessions() as deleting:
            user = await deleting.get_one(User, priya_id)
            await deletion.delete_account(deleting, user, PASSWORD)
        async with sessions() as bidding_session:
            with pytest.raises(NotSignedIn):
                await bidding.place(bidding_session, lot.id, priya_id, 150_00, uuid4())
    finally:
        await engine.dispose()
    await db.rollback()
    linked = await db.scalar(
        select(func.count())
        .select_from(AuctionBidder)
        .where(AuctionBidder.auction_id == lot.id, AuctionBidder.bidder_number > 0)
    )
    assert linked == 0
