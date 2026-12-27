"""The bell's notices: the list, the red dot and the seen mark (REQ-23, REQ-7; STR-70;
docs/mockup.html#b-notices, #b-notices-empty)."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auctions import closing
from app.db.models import Auction, Listing, Notification, Order, User
from app.notify import queue
from tests.accounts.test_deletion import delete, device, person
from tests.auctions.test_bidding import Bidder, People, add_lot, look_again
from tests.auctions.test_closing import end_now
from tests.notify.test_bidding_emails import LOT, TITLE, bid, lot, people, turn_off
from tests.support.tasks import run_tasks

__all__ = ["lot", "people"]

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

# Every auction event the app emails about (REQ-23 AC4), and what each notice's subject is.
BID_KINDS = ("outbid",)
AUCTION_KINDS = ("ending_soon", "won", "lost", "sold", "unsold", "listing_removed")
ORDER_KINDS = ("order_unpaid", "payment_received")
LISTED = (*BID_KINDS, *AUCTION_KINDS, *ORDER_KINDS)
NEVER_LISTED = ("invite", "confirm_email", "password_reset")


async def read(client: AsyncClient, headers: dict[str, str]) -> dict[str, Any]:
    client.cookies.clear()
    response = await client.get("/api/notices", headers=headers)
    assert response.status_code == 200, response.text
    answer: dict[str, Any] = response.json()
    return answer


async def mark_seen(client: AsyncClient, headers: dict[str, str], notice: int) -> None:
    client.cookies.clear()
    response = await client.post(
        "/api/notices/seen", json={"id": notice}, headers=headers
    )
    assert response.status_code == 204, response.text


async def seen_id(db: AsyncSession, user_id: int) -> int | None:
    await look_again(db)
    return await db.scalar(select(User.notices_seen_id).where(User.id == user_id))


async def add(db: AsyncSession, kind: str, subject_id: int, user_id: int) -> int:
    """A notification row, as the feature that sends its email writes it."""
    job = await queue.add(db, kind, subject_id, user_id=user_id)
    await db.commit()
    return job.ids["notification_id"]


async def an_order(db: AsyncSession, auction_id: int, buyer: int, seller: int) -> int:
    order = Order(
        auction_id=auction_id,
        buyer_id=buyer,
        seller_id=seller,
        final_price_cents=4_825_00,
        fee_cents=241_25,
        seller_amount_cents=4_583_75,
        pay_by_at=func.now() + timedelta(hours=48),
    )
    db.add(order)
    await db.commit()
    return order.id


async def published(db: AsyncSession, auction_id: int, number: int) -> None:
    """Gives the lot a number and a title, as publishing does."""
    listing = select(Auction.listing_id).where(Auction.id == auction_id)
    await db.execute(
        update(Listing)
        .where(Listing.id == listing.scalar_subquery())
        .values(lot_number=number, title=f"Lot {number}")
    )
    await db.commit()


async def outbid(sessions: Sessions, people: People, lot: int) -> Bidder:
    """Ana bids $4,500, then Priya $4,800, which passes Ana's maximum. Gives Ana."""
    ana, priya = await people("Ana Weiss"), await people("Priya Raman")
    await bid(sessions, ana, lot, 4_500_00)
    await bid(sessions, priya, lot, 4_800_00)
    return ana


async def test_an_outbid_notice_lights_the_dot_and_names_the_lot_and_its_time(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, people: People, lot: int
) -> None:
    ana = await outbid(sessions, people, lot)
    answer = await read(client, ana.headers)
    assert answer["has_new"] is True
    [notice] = answer["notices"]
    assert notice["kind"] == "outbid"
    assert notice["lot_number"] == LOT
    assert notice["text"] == f"You’ve been outbid on {TITLE}."
    written = await db.scalar(select(Notification.created_at))
    assert written
    assert datetime.fromisoformat(notice["at"]) == written

    await mark_seen(client, ana.headers, notice["id"])
    answer = await read(client, ana.headers)
    assert answer["has_new"] is False
    assert [n["id"] for n in answer["notices"]] == [notice["id"]]


async def test_a_notice_written_after_the_list_was_read_stays_new(
    client: AsyncClient, db: AsyncSession, people: People, lot: int
) -> None:
    ana = await people("Ana Weiss")
    shown = await add(db, "ending_soon", lot, ana.user_id)
    listed = await read(client, ana.headers)
    later = await add(db, "lost", lot, ana.user_id)
    await mark_seen(client, ana.headers, listed["notices"][0]["id"])
    answer = await read(client, ana.headers)
    assert answer["has_new"] is True
    assert [n["id"] for n in answer["notices"]] == [later, shown]
    assert await seen_id(db, ana.user_id) == shown


async def test_25_unseen_show_the_20_newest_and_opening_marks_all_25(
    client: AsyncClient, db: AsyncSession, people: People
) -> None:
    ana, theo = await people("Ana Weiss"), await people("Theo Lind")
    added = []
    for number in range(1300, 1305):
        auction = await add_lot(db, theo.user_id)
        await published(db, auction, number)
        for kind in AUCTION_KINDS[:5]:
            added.append(await add(db, kind, auction, ana.user_id))
    assert len(added) == 25
    answer = await read(client, ana.headers)
    shown = [n["id"] for n in answer["notices"]]
    assert shown == sorted(added, reverse=True)[:20]
    assert answer["has_new"] is True

    await mark_seen(client, ana.headers, shown[0])
    assert (await read(client, ana.headers))["has_new"] is False
    assert await seen_id(db, ana.user_id) == max(added)


async def test_the_notice_shows_with_its_email_turned_off(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, people: People, lot: int
) -> None:
    ana = await people("Ana Weiss")
    await turn_off(db, ana, "outbid")
    await outbid(sessions, people, lot)
    skipped = await db.scalar(select(Notification.skipped_at))
    assert skipped is not None
    answer = await read(client, ana.headers)
    assert [n["kind"] for n in answer["notices"]] == ["outbid"]
    assert answer["has_new"] is True


async def test_link_emails_are_never_listed_and_never_light_the_dot(
    client: AsyncClient, db: AsyncSession, people: People, lot: int
) -> None:
    ana = await people("Ana Weiss")
    assert (await read(client, ana.headers)) == {"notices": [], "has_new": False}
    listed = await add(db, "won", lot, ana.user_id)
    await mark_seen(client, ana.headers, listed)
    links = [await add(db, kind, 1, ana.user_id) for kind in NEVER_LISTED]
    answer = await read(client, ana.headers)
    assert [n["id"] for n in answer["notices"]] == [listed]
    assert answer["has_new"] is False
    # Marking a link email's row as seen cannot move the mark past the newest listed notice.
    await mark_seen(client, ana.headers, max(links))
    assert await seen_id(db, ana.user_id) == listed


async def test_each_auction_kind_is_listed_naming_its_lot(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, people: People, lot: int
) -> None:
    ana = await outbid(sessions, people, lot)
    theo = await people("Theo Lind")
    order = await an_order(db, lot, ana.user_id, theo.user_id)
    for kind in AUCTION_KINDS:
        await add(db, kind, lot, ana.user_id)
    for kind in ORDER_KINDS:
        await add(db, kind, order, ana.user_id)
    notices = (await read(client, ana.headers))["notices"]
    assert sorted(n["kind"] for n in notices) == sorted(LISTED)
    assert {n["lot_number"] for n in notices} == {LOT}
    for notice in notices:
        assert TITLE in notice["text"], notice


async def test_the_close_lists_won_lost_and_sold(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, people: People, lot: int
) -> None:
    ana = await outbid(sessions, people, lot)
    priya, theo = await people("Priya Raman"), await people("Theo Lind")
    await end_now(db, lot)
    await closing.close_due(sessions)
    await run_tasks(sessions, sweep=True)
    assert [n["kind"] for n in (await read(client, ana.headers))["notices"]] == [
        "lost",
        "outbid",
    ]
    assert [n["kind"] for n in (await read(client, priya.headers))["notices"]] == [
        "won"
    ]
    assert [n["kind"] for n in (await read(client, theo.headers))["notices"]] == [
        "sold"
    ]


async def test_with_no_notices_the_list_is_empty(
    client: AsyncClient, people: People
) -> None:
    ana = await people("Ana Weiss")
    assert await read(client, ana.headers) == {"notices": [], "has_new": False}


async def test_the_seen_mark_never_moves_back_or_past_the_newest(
    client: AsyncClient, db: AsyncSession, people: People, lot: int
) -> None:
    ana = await people("Ana Weiss")
    first = await add(db, "ending_soon", lot, ana.user_id)
    second = await add(db, "lost", lot, ana.user_id)
    await mark_seen(client, ana.headers, second)
    await mark_seen(client, ana.headers, first)
    assert await seen_id(db, ana.user_id) == second
    await mark_seen(client, ana.headers, second + 1000)
    assert await seen_id(db, ana.user_id) == second
    third = await add(db, "won", lot, ana.user_id)
    assert (await read(client, ana.headers))["has_new"] is True
    assert third > second


async def test_another_account_reads_and_marks_only_its_own(
    client: AsyncClient, db: AsyncSession, people: People, lot: int
) -> None:
    ana, sam = await people("Ana Weiss"), await people("Sam Okafor")
    anas = await add(db, "lost", lot, ana.user_id)
    sams = await add(db, "ending_soon", lot, sam.user_id)
    assert [n["id"] for n in (await read(client, sam.headers))["notices"]] == [sams]
    await mark_seen(client, sam.headers, anas)
    assert await seen_id(db, ana.user_id) is None
    # Sam's own notice is newer than the ID he gave, so it stays new.
    assert (await read(client, sam.headers))["has_new"] is True
    assert (await read(client, ana.headers))["has_new"] is True


async def test_a_visitor_has_no_notices(client: AsyncClient) -> None:
    assert (await client.get("/api/notices")).status_code == 401
    refused = await client.post("/api/notices/seen", json={"id": 1})
    assert refused.status_code in (401, 403)


async def test_a_deleted_account_loses_its_notices_and_seen_mark(
    client: AsyncClient, db: AsyncSession
) -> None:
    ana = await person(db, "Ana Weiss")
    theo = await person(db, "Theo Lind")
    auction = await add_lot(db, theo.id)
    headers = await device(db, ana)
    notice = await add(db, "ending_soon", auction, ana.id)
    await mark_seen(client, headers, notice)
    assert await seen_id(db, ana.id) == notice
    response = await delete(client, headers)
    assert response.status_code == 204, response.text
    await look_again(db)
    assert await db.scalar(select(func.count()).select_from(Notification)) == 0
    assert await seen_id(db, ana.id) is None


async def test_the_listing_removed_notice_tells_seller_and_bidder_apart(
    client: AsyncClient, db: AsyncSession, people: People, lot: int
) -> None:
    ana, theo = await people("Ana Weiss"), await people("Theo Lind")
    await add(db, "listing_removed", lot, ana.user_id)
    await add(db, "listing_removed", lot, theo.user_id)
    [bidders] = (await read(client, ana.headers))["notices"]
    [sellers] = (await read(client, theo.headers))["notices"]
    assert bidders["text"] == f"{TITLE} was cancelled."
    assert sellers["text"] == f"Your listing {TITLE} was removed."
    lot_number = await db.scalar(
        select(Listing.lot_number)
        .join(Auction, Auction.listing_id == Listing.id)
        .where(Auction.id == lot)
    )
    assert bidders["lot_number"] == sellers["lot_number"] == lot_number
