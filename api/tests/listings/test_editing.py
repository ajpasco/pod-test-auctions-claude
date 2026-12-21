"""Editing a listing before its first bid (REQ-2 AC1, AC2)."""

import asyncio
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auctions import opening
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, ListingPhoto, LogEntry
from app.settings import get_settings
from tests.auctions.test_bidding import bidder_for
from tests.listings.test_drafts import LEICA, MESSAGES, Seller, add_photo, seller_for
from tests.listings.test_photos import storage
from tests.support.accounts import add_user
from tests.support.rows import every_row

# The stand-in for R2, for removing a photo's files.
__all__ = ["storage"]

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

HAS_BID = "This auction has a bid, so it can't be changed."
LOCKED = (
    "The starting price, start time and length are fixed once a listing is live. "
    "To change them, cancel and list again."
)
NOT_FOUND = (
    404,
    {"code": "listing_not_found", "message": "That listing isn't in your account."},
)
# What the edit form sends: every field of `ListingOut` that `ListingIn` takes.
FORM = (*LEICA.keys(),)


@pytest.fixture
async def sessions() -> AsyncIterator[Sessions]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


async def now(db: AsyncSession) -> datetime:
    time: datetime = await db.scalar(select(func.clock_timestamp()))
    await db.rollback()
    return time


class Editor:
    """What the edit page does for one seller and one of their listings."""

    def __init__(self, seller: Seller, listing_id: int, lot_number: int) -> None:
        self.seller, self.listing_id, self.lot_number = seller, listing_id, lot_number

    @property
    def path(self) -> str:
        return f"/api/listings/{self.listing_id}"

    async def read(self) -> dict[str, Any]:
        response = await self.seller.client.get(self.path, headers=self.seller.headers)
        assert response.status_code == 200, response.text
        answer: dict[str, Any] = response.json()
        return answer

    async def form(self) -> dict[str, Any]:
        """The fields as the page fills them in."""
        shown = await self.read()
        return {name: shown[name] for name in FORM}

    async def save(
        self, form: dict[str, Any] | None = None, **changes: Any
    ) -> Response:
        body = (form or await self.form()) | changes
        return await self.seller.client.put(
            self.path, json=body, headers=self.seller.headers
        )

    async def saved(self, **changes: Any) -> dict[str, Any]:
        response = await self.save(**changes)
        assert response.status_code == 200, response.text
        answer: dict[str, Any] = response.json()
        return answer

    @property
    def photos(self) -> str:
        return f"{self.path}/photos"


async def listed(
    client: AsyncClient,
    db: AsyncSession,
    name: str = "Theo Lind",
    starts_in: timedelta | None = None,
    photo_count: int = 1,
) -> Editor:
    """Publishes a Leica for a new seller: Live, or Scheduled `starts_in` from now."""
    seller = await seller_for(client, db, await add_user(db, name))
    await seller.start()
    for position in range(1, photo_count + 1):
        await add_photo(db, seller.draft, position)
    start = (await now(db) + starts_in).isoformat() if starts_in else None
    assert (await seller.save(starts_at=start)).status_code == 200
    published = await client.post(f"{seller.path}/publish", headers=seller.headers)
    assert published.status_code == 200, published.text
    return Editor(seller, seller.draft, published.json()["lot_number"])


async def auction_of(db: AsyncSession, editor: Editor) -> Auction:
    await db.rollback()
    db.expire_all()
    auction = await db.scalar(
        select(Auction).where(Auction.listing_id == editor.listing_id)
    )
    assert auction
    return auction


async def bid_on(client: AsyncClient, db: AsyncSession, editor: Editor) -> Response:
    priya = await bidder_for(client, db, await add_user(db, "Priya Raman"))
    return await priya.bid((await auction_of(db, editor)).id, 250_000)


def assert_refused(response: Response, status: int, code: str, message: str) -> None:
    assert response.status_code == status, response.text
    assert response.json()["code"] == code
    assert response.json()["message"] == message


async def test_a_live_listing_with_no_bids_gets_a_new_title(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    shown = await editor.read()
    assert shown["status"] == "live"
    assert shown["terms_locked"] is True
    assert shown["bid_count"] == 0
    assert len(shown["photos"]) == 1

    saved = await editor.saved(
        title="Leica M6 Classic, black", description="Shutter serviced in 2025."
    )
    assert saved["title"] == "Leica M6 Classic, black"

    lot = await client.get(f"/api/lots/{editor.lot_number}")
    assert lot.json()["title"] == "Leica M6 Classic, black"
    assert lot.json()["description"] == "Shutter serviced in 2025."
    found = await client.get("/api/lots", params={"search": "black"})
    assert [card["lot_number"] for card in found.json()["lots"]] == [editor.lot_number]
    mine = await client.get("/api/my-listings", headers=editor.seller.headers)
    assert mine.json()["listings"][0]["title"] == "Leica M6 Classic, black"


async def test_a_scheduled_listing_opens_at_its_new_start(
    client: AsyncClient, db: AsyncSession, sessions: Sessions
) -> None:
    editor = await listed(client, db, starts_in=timedelta(days=2))
    shown = await editor.read()
    assert (shown["status"], shown["terms_locked"]) == ("scheduled", False)

    start = await now(db) + timedelta(seconds=2)
    saved = await editor.saved(
        starts_at=start.isoformat(), starting_price_cents=90_000, length_days=5
    )
    assert saved["starting_price_cents"] == 90_000
    assert saved["length_days"] == 5
    auction = await auction_of(db, editor)
    assert auction.status == "scheduled"
    assert abs(auction.starts_at - start) < timedelta(milliseconds=1)
    assert auction.ends_at - auction.starts_at == timedelta(days=5)
    assert auction.current_price_cents == 90_000

    await asyncio.sleep(2.2)
    await opening.open_due(sessions)
    auction = await auction_of(db, editor)
    assert auction.status == "live"
    opened = await db.scalar(
        select(LogEntry).where(
            LogEntry.auction_id == auction.id, LogEntry.sequence == 1
        )
    )
    assert opened
    assert opened.data["start"] == 90_000
    assert opened.data["ends"] - opened.data["starts"] == 5 * 24 * 3600 * 1000


async def test_a_scheduled_listing_can_start_now(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db, starts_in=timedelta(days=2))
    saved = await editor.saved(starts_at=None)
    assert saved["status"] == "live"
    assert saved["terms_locked"] is True
    assert (await auction_of(db, editor)).status == "live"


async def test_an_edit_keeps_to_the_rules_of_a_new_listing(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db, starts_in=timedelta(days=2))
    before = await every_row(db)
    late = (await now(db) + timedelta(days=8)).isoformat()
    for name, value in [
        ("title", "W" * 81),
        ("title", " "),
        ("description", None),
        ("category", "Boats"),
        ("location", ""),
        ("starting_price_cents", 99),
        ("length_days", 2),
        ("starts_at", late),
    ]:
        response = await editor.save(**{name: value})
        assert response.status_code == 422, response.text
        assert response.json()["fields"] == {name: MESSAGES[name]}
    assert await every_row(db) == before


async def test_a_new_price_for_a_live_listing_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    form = await editor.form()
    before = await every_row(db)
    later = (await now(db) + timedelta(days=1)).isoformat()
    for change in (
        {"starting_price_cents": 100_000},
        {"length_days": 7},
        {"starts_at": later},
        {"title": "Leica M6", "starting_price_cents": 100_000},
    ):
        assert_refused(await editor.save(form, **change), 409, "terms_locked", LOCKED)
    assert await every_row(db) == before


async def test_an_edit_after_a_bid_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db, photo_count=2)
    form = await editor.form()
    assert (await bid_on(client, db, editor)).status_code == 201
    before = await every_row(db)
    headers = editor.seller.headers
    photo_id = (await editor.read())["photos"][0]["id"]
    answers = [
        await editor.save(form, title="Leica M6"),
        await client.post(
            editor.photos,
            json={"content_type": "image/jpeg", "size_bytes": 1000},
            headers=headers,
        ),
        await client.delete(f"{editor.photos}/{photo_id}", headers=headers),
    ]
    for answer in answers:
        assert_refused(answer, 409, "listing_has_bid", HAS_BID)
    assert await every_row(db) == before
    assert (await client.get(f"/api/lots/{editor.lot_number}")).json()[
        "title"
    ] == "Leica M6 Classic"


@pytest.mark.parametrize("status", ["unsold", "cancelled"])
async def test_a_closed_listing_cannot_be_edited(
    client: AsyncClient, db: AsyncSession, status: str
) -> None:
    editor = await listed(client, db)
    form = await editor.form()
    await db.execute(
        update(Auction)
        .where(Auction.listing_id == editor.listing_id)
        .values(status=status)
    )
    await db.commit()
    before = await every_row(db)
    assert_refused(
        await editor.save(form, title="Leica M6"),
        409,
        "auction_ended",
        "This auction has ended.",
    )
    assert await every_row(db) == before


@pytest.mark.parametrize("first", ["bid", "edit"])
async def test_a_bid_and_an_edit_at_the_same_moment(
    client: AsyncClient, db: AsyncSession, first: str
) -> None:
    """Whichever takes the auction's lock first wins. The other is refused only if the bid won."""
    editor = await listed(client, db)
    form = await editor.form()
    priya = await bidder_for(client, db, await add_user(db, "Priya Raman"))
    auction_id = (await auction_of(db, editor)).id
    # Both wait for the test's lock, in the order they arrive.
    await db.execute(select(Auction.id).with_for_update())
    starts = {
        "bid": lambda: priya.bid(auction_id, 250_000),
        "edit": lambda: editor.save(form, title="Leica M6, edited"),
    }
    order = [first, *(name for name in starts if name != first)]
    tasks = {}
    for name in order:
        tasks[name] = asyncio.create_task(starts[name]())
        await asyncio.sleep(0.5)
    assert not any(task.done() for task in tasks.values())
    await db.commit()
    bid, edit = await tasks["bid"], await tasks["edit"]

    assert bid.status_code == 201, bid.text
    title = (await client.get(f"/api/lots/{editor.lot_number}")).json()["title"]
    if first == "bid":
        assert_refused(edit, 409, "listing_has_bid", HAS_BID)
        assert title == "Leica M6 Classic"
    else:
        assert edit.status_code == 200, edit.text
        assert title == "Leica M6, edited"


async def test_a_bid_waiting_on_an_edit_gets_the_new_price(
    client: AsyncClient, db: AsyncSession
) -> None:
    """A Scheduled lot moved to start now at a higher price: a bid that waited for the edit is
    checked against the new price, not the one it saw before the wait (STR-22 QA D1)."""
    editor = await listed(client, db, starts_in=timedelta(hours=1))
    form = await editor.form()
    priya = await bidder_for(client, db, await add_user(db, "Priya Raman"))
    auction_id = (await auction_of(db, editor)).id
    await db.execute(select(Auction.id).with_for_update())
    edit = asyncio.create_task(
        editor.save(form, starting_price_cents=500_000, starts_at=None)
    )
    await asyncio.sleep(0.5)
    bid = asyncio.create_task(priya.bid(auction_id, 250_000))
    await asyncio.sleep(0.5)
    assert not edit.done() and not bid.done()
    await db.commit()

    assert (await edit).status_code == 200, (await edit).text
    refused = await bid
    assert refused.status_code == 422, refused.text
    assert refused.json()["code"] == "maximum_out_of_range"
    assert refused.json()["message"].startswith("Enter $5,000 to ")
    auction = await auction_of(db, editor)
    assert auction.bid_count == 0
    assert auction.status == "live"


async def test_going_live_while_the_form_is_open_locks_the_terms(
    client: AsyncClient, db: AsyncSession, sessions: Sessions
) -> None:
    editor = await listed(client, db, starts_in=timedelta(days=2))
    form = await editor.form()
    await db.execute(
        update(Auction).values(starts_at=func.clock_timestamp() - timedelta(seconds=1))
    )
    await db.commit()
    await opening.open_due(sessions)
    before = await every_row(db)

    assert_refused(
        await editor.save(form, title="Leica M6", starting_price_cents=100_000),
        409,
        "terms_locked",
        LOCKED,
    )
    assert await every_row(db) == before
    # The same form with its terms as they were is saved.
    saved = await editor.saved(**(form | {"title": "Leica M6"}))
    assert (saved["title"], saved["status"]) == ("Leica M6", "live")


async def test_a_due_listing_the_worker_has_not_opened_is_locked_too(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db, starts_in=timedelta(days=2))
    form = await editor.form()
    await db.execute(
        update(Auction).values(starts_at=func.clock_timestamp() - timedelta(seconds=1))
    )
    await db.commit()
    assert (await editor.read())["terms_locked"] is True
    assert_refused(await editor.save(form, length_days=7), 409, "terms_locked", LOCKED)


async def test_another_seller_cannot_read_or_edit_it(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    form = await editor.form()
    photo_id = (await editor.read())["photos"][0]["id"]
    priya = await seller_for(client, db, await add_user(db, "Priya Raman"))
    before = await every_row(db)
    answers = [
        await client.get(editor.path, headers=priya.headers),
        await client.put(
            editor.path, json=form | {"title": "Mine"}, headers=priya.headers
        ),
    ]
    assert [(each.status_code, each.json()) for each in answers] == [NOT_FOUND] * 2
    for answer in (
        await client.post(
            editor.photos,
            json={"content_type": "image/jpeg", "size_bytes": 1000},
            headers=priya.headers,
        ),
        await client.delete(f"{editor.photos}/{photo_id}", headers=priya.headers),
    ):
        assert answer.status_code == 404
    assert await every_row(db) == before

    client.cookies.clear()
    assert (await client.get(editor.path)).status_code == 401
    assert (await client.put(editor.path, json=form)).status_code in (401, 403)


async def test_a_draft_is_not_edited_here(
    client: AsyncClient, db: AsyncSession
) -> None:
    seller = await seller_for(client, db, await add_user(db, "Theo Lind"))
    await seller.start()
    answer = await client.get(f"/api/listings/{seller.draft}", headers=seller.headers)
    assert (answer.status_code, answer.json()) == NOT_FOUND


@pytest.mark.usefixtures("storage")
async def test_removing_every_photo_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db, photo_count=2)
    headers = editor.seller.headers
    first, second = [photo["id"] for photo in (await editor.read())["photos"]]
    removed = await client.delete(f"{editor.photos}/{first}", headers=headers)
    assert removed.status_code == 204, removed.text
    before = await every_row(db)
    assert_refused(
        await client.delete(f"{editor.photos}/{second}", headers=headers),
        409,
        "too_few_photos",
        "Add 1 to 8 photos.",
    )
    assert await every_row(db) == before
    assert [photo["id"] for photo in (await editor.read())["photos"]] == [second]
    # The form saves as it is.
    await editor.saved(title="Leica M6")


async def test_a_new_photo_can_be_added_to_a_live_listing(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    asked = await client.post(
        editor.photos,
        json={"content_type": "image/jpeg", "size_bytes": 1000},
        headers=editor.seller.headers,
    )
    assert asked.status_code == 201, asked.text
    assert asked.json()["photo"]["state"] == "checking"
    assert len((await editor.read())["photos"]) == 2


async def test_a_save_waits_for_every_photo(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    await add_photo(db, editor.listing_id, 2, "checking")
    response = await editor.save(title="Leica M6")
    assert response.status_code == 422, response.text
    assert response.json()["fields"] == {"photos": "Wait until every photo is added."}


async def test_a_first_photo_not_ready_leaves_the_pages_working(
    client: AsyncClient, db: AsyncSession
) -> None:
    """The catalog, the lot and My listings show the first ready photo (BUG-93)."""
    editor = await listed(client, db, photo_count=3)
    await db.execute(
        update(ListingPhoto)
        .where(ListingPhoto.listing_id == editor.listing_id, ListingPhoto.position == 1)
        .values(checked_at=None, small_key=None, medium_key=None, large_key=None)
    )
    await db.execute(
        update(ListingPhoto)
        .where(ListingPhoto.listing_id == editor.listing_id, ListingPhoto.position == 2)
        .values(small_key=None, medium_key=None, large_key=None)
    )
    await db.commit()
    third = "photos/3/400.webp"

    catalog = await client.get("/api/lots")
    assert catalog.status_code == 200, catalog.text
    assert [card["photo"]["small_url"] for card in catalog.json()["lots"]] == [
        f"{get_settings().r2_public_base_url.rstrip('/')}/{third}"
    ]
    lot = await client.get(f"/api/lots/{editor.lot_number}")
    assert lot.status_code == 200, lot.text
    assert lot.json()["photo"]["small_url"].endswith(third)
    assert [photo["small_url"][-len(third) :] for photo in lot.json()["photos"]] == [
        third
    ]
    mine = await client.get("/api/my-listings", headers=editor.seller.headers)
    assert mine.status_code == 200, mine.text
    assert mine.json()["listings"][0]["photo"]["small_url"].endswith(third)


async def test_the_listing_row_is_the_one_changed(
    client: AsyncClient, db: AsyncSession
) -> None:
    """An edit changes the listing in place: same lot number, same auction, no new log entry."""
    editor = await listed(client, db)
    auction_id = (await auction_of(db, editor)).id
    entries = await db.scalar(
        select(func.count())
        .select_from(LogEntry)
        .where(LogEntry.auction_id == auction_id)
    )
    await editor.saved(location="Saint Paul, MN")
    await db.rollback()
    assert (
        await db.scalar(
            select(func.count())
            .select_from(LogEntry)
            .where(LogEntry.auction_id == auction_id)
        )
        == entries
    )
    listing = await db.get(Listing, editor.listing_id, populate_existing=True)
    assert listing
    assert (listing.location, listing.lot_number) == (
        "Saint Paul, MN",
        editor.lot_number,
    )
