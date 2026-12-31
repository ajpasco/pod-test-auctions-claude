"""An admin finds a listing and removes it with a reason (STR-48: REQ-11 AC1, AC3 to AC5, REQ-7,
REQ-10; docs/mockup.html#a-listings, #a-remove, #a-removed, #b-cancelled, #m-removed,
#m-removed-seller). The reason goes only into the admin log (D-22). Also BUG-104: a lot that two
deleted accounts bid on still opens for a visitor."""

import asyncio
import json
import os
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from procrastinate.testing import InMemoryConnector
from sqlalchemy import event, select, update
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks
from app.auctions import closing
from app.db.models import (
    AdminAction,
    Auction,
    AuctionBidder,
    Listing,
    ListingPhoto,
    LogEntry,
    User,
)
from app.jobs import Job
from app.log.fingerprints import FIRST_PREVIOUS, body, fingerprint
from tests.admin.test_invites import add_admin, browser
from tests.auctions.test_bidding import Bidder, bidder_for
from tests.listings.test_editing import Editor, auction_of, listed
from tests.notify.conftest import Postmark
from tests.support.accounts import add_user
from tests.support.rows import every_row
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

PATH = "/api/admin/listings"
TITLE = "Leica M6 Classic"
REASON = "The maker's mark doesn't match the photos."
NO_REASON = "Give a reason of up to 500 characters."
ENDED = {"code": "auction_ended", "message": "This auction has ended."}
TO_SELLER = "Your listing was removed"
TO_BIDDERS = f"{TITLE} was cancelled"


@pytest.fixture
async def admin(db: AsyncSession) -> dict[str, str]:
    return await browser(db, await add_admin(db))


def address(name: str) -> str:
    """The email `add_user` gives a person."""
    return f"{name.lower().replace(' ', '.')}@example.com"


async def removal(
    client: AsyncClient,
    headers: dict[str, str],
    listing_id: int,
    reason: object = REASON,
) -> tuple[Response, list[Job]]:
    """Asks to remove a listing, as the dialog does, and gives the jobs the API queued."""
    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue):
        response = await client.post(
            f"{PATH}/{listing_id}/remove", json={"reason": reason}, headers=headers
        )
    jobs = [Job(job["task_name"], job["args"]) for job in queue.jobs.values()]
    return response, jobs


async def remove(
    client: AsyncClient,
    headers: dict[str, str],
    sessions: Sessions,
    listing_id: int,
    reason: str = REASON,
) -> dict[str, Any]:
    """Removes a listing, then sends whatever email it queued."""
    response, jobs = await removal(client, headers, listing_id, reason)
    assert response.status_code == 200, response.text
    await run_tasks(sessions, *jobs)
    answer: dict[str, Any] = response.json()
    return answer


async def bidders(client: AsyncClient, db: AsyncSession) -> list[Bidder]:
    return [
        await bidder_for(client, db, await add_user(db, name))
        for name in ("Ana Weiss", "Priya Raman", "Sam Okafor")
    ]


async def six_bids(client: AsyncClient, db: AsyncSession, editor: Editor) -> int:
    """Ana, Priya and Sam bid twice each, each above the last. Gives the auction's ID."""
    auction_id = (await auction_of(db, editor)).id
    people = await bidders(client, db)
    for turn, dollars in enumerate((2_500, 2_600, 2_700, 2_800, 2_900, 3_000)):
        await people[turn % 3].accepted(auction_id, dollars * 100)
    return auction_id


async def log_of(db: AsyncSession, auction_id: int) -> list[LogEntry]:
    await db.rollback()
    db.expire_all()
    return list(
        await db.scalars(
            select(LogEntry)
            .where(LogEntry.auction_id == auction_id)
            .order_by(LogEntry.sequence)
        )
    )


async def admin_lines(db: AsyncSession) -> list[AdminAction]:
    await db.rollback()
    return list(
        await db.scalars(
            select(AdminAction).where(AdminAction.action == "remove_listing")
        )
    )


def removal_emails(postmark: Postmark) -> list[tuple[str, str]]:
    return sorted(
        (message["To"], message["Subject"])
        for message in postmark.messages
        if message["Subject"] in (TO_SELLER, TO_BIDDERS)
    )


async def status_of(db: AsyncSession, editor: Editor) -> str:
    return (await auction_of(db, editor)).status


# Removing


async def test_a_live_lot_with_6_bids_from_3_bidders_is_cancelled_and_4_emails_go(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    admin: dict[str, str],
    postmark: Postmark,
) -> None:
    editor = await listed(client, db)
    auction_id = await six_bids(client, db, editor)

    answer = await remove(client, admin, sessions, editor.listing_id)

    assert answer["status"] == "cancelled"
    assert answer["lot_number"] == editor.lot_number
    assert answer["bid_count"] == 6
    assert await status_of(db, editor) == "cancelled"
    log = await log_of(db, auction_id)
    assert [entry.kind for entry in log].count("bid") == 6
    last = log[-1]
    assert last.kind == "cancelled"
    assert last.data["by"] == "admin"
    assert "reason" not in last.data
    # Its maximums stay sealed: no reveal, and no bid entry holds a maximum.
    assert "revealed" not in [entry.kind for entry in log]
    for entry in log:
        assert "maximum" not in json.dumps(entry.data)
    (line,) = await admin_lines(db)
    assert (line.listing_id, line.reason) == (editor.listing_id, REASON)
    assert removal_emails(postmark) == sorted(
        [
            (address("Theo Lind"), TO_SELLER),
            (address("Ana Weiss"), TO_BIDDERS),
            (address("Priya Raman"), TO_BIDDERS),
            (address("Sam Okafor"), TO_BIDDERS),
        ]
    )
    to_bidder = next(m for m in postmark.messages if m["Subject"] == TO_BIDDERS)
    assert (
        f"An admin removed {TITLE}. Your bid no longer counts, and no payment is due."
        in to_bidder["TextBody"]
    )
    assert "View lot: http://localhost" in to_bidder["TextBody"]
    assert f"/lots/{editor.lot_number}" in to_bidder["TextBody"]
    to_seller = next(m for m in postmark.messages if m["Subject"] == TO_SELLER)
    assert (
        f"An admin removed {TITLE}, and its auction is cancelled."
        in to_seller["TextBody"]
    )
    assert "See my listings: http" in to_seller["TextBody"]
    assert "/my-listings" in to_seller["TextBody"]


async def test_a_scheduled_lot_with_no_bids_is_cancelled_and_only_the_seller_is_told(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    admin: dict[str, str],
    postmark: Postmark,
) -> None:
    editor = await listed(client, db, starts_in=timedelta(hours=2))
    assert await status_of(db, editor) == "scheduled"

    answer = await remove(client, admin, sessions, editor.listing_id)

    assert answer["status"] == "cancelled"
    assert await status_of(db, editor) == "cancelled"
    assert removal_emails(postmark) == [(address("Theo Lind"), TO_SELLER)]
    assert len(await admin_lines(db)) == 1


async def test_the_reason_is_in_no_public_log_saved_log_or_email(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    admin: dict[str, str],
    postmark: Postmark,
) -> None:
    editor = await listed(client, db)
    auction_id = await six_bids(client, db, editor)
    secret = "Ines Moreau at ines.moreau@example.com said it is stolen"

    await remove(client, admin, sessions, editor.listing_id, secret)

    public = await client.get(f"/api/auctions/{auction_id}/log")
    assert public.status_code == 200, public.text
    assert public.json()["entries"][0]["kind"] == "cancelled"
    assert public.json()["entries"][0]["data"]["by"] == "admin"
    saved = await client.get(f"/api/auctions/{auction_id}/log/file")
    assert saved.status_code == 200, saved.text
    lot = await client.get(f"/api/lots/{editor.lot_number}")
    assert lot.status_code == 200, lot.text
    stored = json.dumps([entry.data for entry in await log_of(db, auction_id)])
    emails = json.dumps(postmark.messages)
    assert removal_emails(postmark)
    for text in (public.text, saved.text, lot.text, stored, emails):
        assert secret not in text
        assert "Ines" not in text
    # Only the admin log has it.
    log = await client.get("/api/admin/log", headers=admin)
    assert log.status_code == 200, log.text
    assert log.json()["entries"][0]["reason"] == secret
    assert log.json()["entries"][0]["lot_number"] == editor.lot_number


@pytest.mark.parametrize("reason", ["", "   ", "x" * 501, None])
async def test_no_reason_or_one_too_long_is_refused_and_nothing_changes(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str], reason: object
) -> None:
    editor = await listed(client, db)
    await db.rollback()
    before = await every_row(db)

    response, jobs = await removal(client, admin, editor.listing_id, reason)

    assert response.status_code == 422, response.text
    assert response.json()["fields"] == {"reason": NO_REASON}
    assert jobs == []
    assert await every_row(db) == before


async def test_500_characters_is_enough(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, admin: dict[str, str]
) -> None:
    editor = await listed(client, db)
    await remove(client, admin, sessions, editor.listing_id, "x" * 500)
    (line,) = await admin_lines(db)
    assert line.reason == "x" * 500


async def test_a_lot_that_closed_while_the_dialog_was_open_is_refused_and_stands(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, admin: dict[str, str]
) -> None:
    editor = await listed(client, db)
    auction_id = await six_bids(client, db, editor)
    await db.execute(
        update(Auction)
        .where(Auction.id == auction_id)
        .values(ends_at=Auction.ends_at - timedelta(days=4))
    )
    await db.commit()
    async with sessions.begin() as worker:
        await closing.close(worker, auction_id)
    await db.rollback()
    before = await every_row(db)

    response, jobs = await removal(client, admin, editor.listing_id)

    assert response.status_code == 409, response.text
    assert response.json() == ENDED
    assert jobs == []
    assert await every_row(db) == before
    assert await status_of(db, editor) == "sold"


async def test_a_lot_past_its_end_but_not_yet_closed_is_refused_too(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    editor = await listed(client, db)
    auction_id = await six_bids(client, db, editor)
    await db.execute(
        update(Auction)
        .where(Auction.id == auction_id)
        .values(ends_at=Auction.ends_at - timedelta(days=4))
    )
    await db.commit()
    before = await every_row(db)

    response, _ = await removal(client, admin, editor.listing_id)

    assert response.status_code == 409, response.text
    assert response.json() == ENDED
    assert await every_row(db) == before


@pytest.mark.parametrize("first", ["bid", "remove"])
async def test_a_bid_at_the_same_moment_is_logged_before_the_cancellation_or_refused(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str], first: str
) -> None:
    editor = await listed(client, db)
    auction_id = (await auction_of(db, editor)).id
    priya = await bidder_for(client, db, await add_user(db, "Priya Raman"))
    # Both wait for the test's lock, in the order they arrive.
    await db.execute(
        select(Auction.id).where(Auction.id == auction_id).with_for_update()
    )
    starts = {
        "bid": lambda: priya.bid(auction_id, 250_000),
        "remove": lambda: removal(client, admin, editor.listing_id),
    }
    order = [first, *(name for name in starts if name != first)]
    running: dict[str, asyncio.Task[Any]] = {}
    for name in order:
        running[name] = asyncio.create_task(starts[name]())
        await asyncio.sleep(0.5)
    assert not any(task.done() for task in running.values())
    await db.commit()
    bid: Response = await running["bid"]
    removed, _ = await running["remove"]

    assert removed.status_code == 200, removed.text
    kinds = [entry.kind for entry in await log_of(db, auction_id)]
    assert kinds[-1] == "cancelled"
    if first == "bid":
        assert bid.status_code == 201, bid.text
        assert kinds == ["opened", "bid", "cancelled"]
    else:
        assert bid.status_code == 409, bid.text
        assert bid.json()["code"] == "auction_cancelled"
        assert kinds == ["opened", "cancelled"]


async def test_removing_twice_cancels_once_and_sends_one_set_of_emails(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    admin: dict[str, str],
    postmark: Postmark,
) -> None:
    editor = await listed(client, db)
    auction_id = await six_bids(client, db, editor)

    # Two at once, as from two tabs, then a third later. One queue stands in for both, because
    # swapping it twice at once would leave the stand-in in place for later tests.
    def post(reason: str) -> Any:
        return client.post(
            f"{PATH}/{editor.listing_id}/remove", json={"reason": reason}, headers=admin
        )

    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue):
        first, second = await asyncio.gather(post(REASON), post("A second reason."))
    both = [Job(job["task_name"], job["args"]) for job in queue.jobs.values()]
    third, third_jobs = await removal(client, admin, editor.listing_id, "A third.")
    await run_tasks(sessions, *both, *third_jobs, sweep=True)

    for response in (first, second, third):
        assert response.status_code == 200, response.text
        assert response.json()["status"] == "cancelled"
    kinds = [entry.kind for entry in await log_of(db, auction_id)]
    assert kinds.count("cancelled") == 1
    assert len(await admin_lines(db)) == 1
    assert len(removal_emails(postmark)) == 4


async def test_an_ordinary_account_or_a_visitor_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    ordinary = await browser(db, await add_user(db, "Priya Raman"))
    await db.rollback()
    before = await every_row(db)

    removed, jobs = await removal(client, ordinary, editor.listing_id)
    found = await client.get(PATH, params={"search": TITLE}, headers=ordinary)
    signed_out = await client.post(
        f"{PATH}/{editor.listing_id}/remove", json={"reason": REASON}
    )

    for response in (removed, found):
        assert response.status_code == 403, response.text
        assert response.json()["code"] == "not_admin"
    assert signed_out.status_code in (401, 403), signed_out.text
    assert jobs == []
    assert await every_row(db) == before


async def test_a_draft_or_an_unknown_listing_is_not_found(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    editor = await listed(client, db)
    seller = editor.seller
    await seller.start()
    await db.rollback()
    before = await every_row(db)

    for listing_id in (seller.draft, editor.listing_id + 1000):
        response, _ = await removal(client, admin, listing_id)
        assert response.status_code == 404, response.text
        assert response.json()["code"] == "listing_not_found"
    assert await every_row(db) == before


# Finding


async def find(
    client: AsyncClient, headers: dict[str, str], search: str
) -> dict[str, Any]:
    response = await client.get(PATH, params={"search": search}, headers=headers)
    assert response.status_code == 200, response.text
    answer: dict[str, Any] = response.json()
    return answer


async def test_an_admin_finds_listings_by_lot_number_part_of_a_title_or_nothing(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    leica = await listed(client, db)
    other = await listed(client, db, name="Marcus Bell")
    await db.execute(
        update(Listing).where(Listing.id == other.listing_id).values(title="Braun T3")
    )
    await db.commit()
    # A draft is no listing yet.
    await other.seller.start()

    by_number = await find(client, admin, str(leica.lot_number))
    assert [row["id"] for row in by_number["listings"]] == [leica.listing_id]
    (row,) = by_number["listings"]
    assert row == {
        "id": leica.listing_id,
        "lot_number": leica.lot_number,
        "title": TITLE,
        "status": "live",
        "price_cents": 242_500,
        "bid_count": 0,
        "seller_name": "Theo Lind",
        "photo": photo_of(1),
        # Its value is checked in test_admin_listings_live.py (STR-83).
        "ends_at": row["ends_at"],
    }
    for part in ("m6", "LEICA M", "Classic"):
        found = await find(client, admin, part)
        assert [row["id"] for row in found["listings"]] == [leica.listing_id], part
    assert [
        row["title"] for row in (await find(client, admin, "braun"))["listings"]
    ] == ["Braun T3"]
    for nothing in ("Rolex", "%", "_", "99999999999"):
        found = await find(client, admin, nothing)
        assert found["listings"] == [], nothing
        assert (found["page"], found["pages"]) == (1, 1)
    # No search lists them all, newest first.
    every = await find(client, admin, "")
    assert [row["id"] for row in every["listings"]] == [
        other.listing_id,
        leica.listing_id,
    ]


def photo_of(position: int) -> dict[str, str]:
    """The copies `add_photo` gives a listing's photo at this position."""
    base = os.environ["R2_PUBLIC_BASE_URL"]
    return {
        f"{size}_url": f"{base}/photos/{position}/{width}.webp"
        for size, width in (("small", 400), ("medium", 800), ("large", 1600))
    }


async def without_photo(db: AsyncSession, editor: Editor) -> None:
    """Its photo was refused after it was published, so it has none to show (BUG-93)."""
    await db.execute(
        update(ListingPhoto)
        .where(ListingPhoto.listing_id == editor.listing_id)
        .values(small_key=None, medium_key=None, large_key=None)
    )
    await db.commit()


async def test_each_row_has_the_lots_first_photo_or_none_read_in_one_query(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    with_one = await listed(client, db)
    with_two = await listed(client, db, name="Marcus Bell", photo_count=2)
    bare = await listed(client, db, name="Ana Weiss")
    await without_photo(db, bare)

    photo_queries: list[str] = []

    def count(*args: Any) -> None:
        statement: str = args[2]
        if "listing_photos" in statement:
            photo_queries.append(statement)

    event.listen(Engine, "before_cursor_execute", count)
    try:
        found = await find(client, admin, "")
    finally:
        event.remove(Engine, "before_cursor_execute", count)
    photos = {row["id"]: row["photo"] for row in found["listings"]}
    assert photos == {
        with_one.listing_id: photo_of(1),
        with_two.listing_id: photo_of(1),
        bare.listing_id: None,
    }
    # The photos come with the list, not one query per row.
    assert len(photo_queries) == 1, photo_queries


async def test_the_row_after_a_removal_keeps_its_photo_or_none(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, admin: dict[str, str]
) -> None:
    pictured = await listed(client, db)
    bare = await listed(client, db, name="Marcus Bell")
    await without_photo(db, bare)
    assert (await remove(client, admin, sessions, pictured.listing_id))[
        "photo"
    ] == photo_of(1)
    assert (await remove(client, admin, sessions, bare.listing_id))["photo"] is None
    rows = (await find(client, admin, TITLE))["listings"]
    assert {row["id"]: row["photo"] for row in rows} == {
        pictured.listing_id: photo_of(1),
        bare.listing_id: None,
    }


async def test_a_removed_listing_is_found_as_cancelled(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, admin: dict[str, str]
) -> None:
    editor = await listed(client, db)
    await remove(client, admin, sessions, editor.listing_id)
    (row,) = (await find(client, admin, TITLE))["listings"]
    assert row["status"] == "cancelled"


# The lot


async def test_the_lot_says_an_admin_removed_it_and_no_one_won(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, admin: dict[str, str]
) -> None:
    removed = await listed(client, db)
    await six_bids(client, db, removed)
    by_seller = await listed(client, db, name="Marcus Bell")
    cancelled = await by_seller.seller.client.post(
        f"{by_seller.path}/cancel", headers=by_seller.seller.headers
    )
    assert cancelled.status_code == 204, cancelled.text

    await remove(client, admin, sessions, removed.listing_id)

    lot = (await client.get(f"/api/lots/{removed.lot_number}")).json()
    assert lot["status"] == "cancelled"
    assert lot["removed_by_admin"] is True
    assert lot["winner_bidder_number"] is None
    own = (await client.get(f"/api/lots/{by_seller.lot_number}")).json()
    assert own["removed_by_admin"] is False


async def test_a_reason_with_accents_and_quotes_is_kept_and_the_log_still_verifies(
    client: AsyncClient, db: AsyncSession, sessions: Sessions, admin: dict[str, str]
) -> None:
    editor = await listed(client, db)
    auction_id = await six_bids(client, db, editor)
    reason = 'Pièce « fausse » — l\'étiquette dit "1958", pas 1962.'

    await remove(client, admin, sessions, editor.listing_id, reason)

    (line,) = await admin_lines(db)
    assert line.reason == reason
    shown = (await client.get("/api/admin/log", headers=admin)).json()
    assert shown["entries"][0]["reason"] == reason
    saved = await client.get(f"/api/auctions/{auction_id}/log/file")
    assert saved.status_code == 200, saved.text
    entries = saved.json()["entries"]
    assert entries[-1]["kind"] == "cancelled"
    previous = FIRST_PREVIOUS
    for seq, entry in enumerate(entries, start=1):
        assert (entry["seq"], entry["previous"]) == (seq, previous)
        found = fingerprint(
            previous,
            body(
                lot=editor.lot_number, seq=seq, kind=entry["kind"], data=entry["data"]
            ),
        )
        assert entry["hash"] == found
        previous = found


# BUG-104


async def test_a_lot_two_deleted_accounts_bid_on_still_opens_for_a_visitor(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    auction_id = await six_bids(client, db, editor)
    # Deleting an account empties its links to its bidder numbers (STR-51).
    deleted = list(
        await db.scalars(
            select(User.id).where(
                User.email.in_([address("Ana Weiss"), address("Sam Okafor")])
            )
        )
    )
    await db.execute(
        update(AuctionBidder)
        .where(
            AuctionBidder.auction_id == auction_id, AuctionBidder.user_id.in_(deleted)
        )
        .values(user_id=None)
    )
    await db.commit()

    lot = await client.get(f"/api/lots/{editor.lot_number}")

    assert lot.status_code == 200, lot.text
    assert lot.json()["viewer"] is None
    assert lot.json()["bid_count"] == 6
