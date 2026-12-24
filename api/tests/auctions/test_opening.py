"""Publishing a listing, and opening its auction on time (REQ-2 AC4, AC5, REQ-10 AC1)."""

import asyncio
import os
import subprocess
import sys
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import boto3
import httpx
import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import worker
from app.auctions import clock, opening
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, AuctionBidder, Listing, ListingPhoto, LogEntry, User
from app.log.fingerprints import FIRST_PREVIOUS, body, fingerprint
from app.seed import sample
from app.settings import get_settings
from local.storage import file_of
from tests.listings.test_drafts import NOT_FOUND, Seller, add_photo, seller_for
from tests.log.test_chain import lot_of
from tests.support.accounts import add_user
from tests.support.rows import every_row
from tests.support.servers import API, port, run, running, status, wait_until

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

# The draft's length.
LENGTH = timedelta(days=3)


@pytest.fixture
async def sessions() -> AsyncIterator[Sessions]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


@pytest.fixture
async def seller(client: AsyncClient, db: AsyncSession) -> Seller:
    """Theo, with a draft that is ready to publish and starts now."""
    return await ready(client, db, "Theo Lind")


async def ready(client: AsyncClient, db: AsyncSession, name: str) -> Seller:
    seller = await seller_for(client, db, await add_user(db, name))
    await seller.start()
    await add_photo(db, seller.draft)
    assert (await seller.save()).status_code == 200
    return seller


async def publish(seller: Seller) -> Response:
    return await seller.client.post(f"{seller.path}/publish", headers=seller.headers)


async def published(seller: Seller) -> dict[str, Any]:
    response = await publish(seller)
    assert response.status_code == 200, response.text
    answer: dict[str, Any] = response.json()
    return answer


async def schedule(
    seller: Seller, db: AsyncSession, from_now: timedelta = timedelta(days=1)
) -> datetime:
    """Publishes the draft for a later time, and returns that time."""
    start = await now(db) + from_now
    assert (await seller.save(starts_at=start.isoformat())).status_code == 200
    assert (await published(seller))["status"] == "scheduled"
    return start


async def now(db: AsyncSession) -> datetime:
    time = await db.scalar(select(func.clock_timestamp()))
    assert time
    return time


async def pass_the_start(db: AsyncSession) -> None:
    """Moves auctions set for a day from now to an hour ago, as if no worker had run since."""
    earlier = timedelta(days=1, hours=1)
    await db.execute(
        update(Auction).values(
            starts_at=Auction.starts_at - earlier, ends_at=Auction.ends_at - earlier
        )
    )
    await db.commit()


async def auctions(db: AsyncSession) -> list[Auction]:
    await db.rollback()
    found = await db.scalars(
        select(Auction).order_by(Auction.id).execution_options(populate_existing=True)
    )
    return list(found)


async def entries(db: AsyncSession) -> list[LogEntry]:
    # Not a rollback, which would make the test's auctions unreadable.
    await db.commit()
    return list(await db.scalars(select(LogEntry).order_by(LogEntry.auction_id)))


def in_ms(time: datetime) -> int:
    return (time - datetime(1970, 1, 1, tzinfo=UTC)) // timedelta(milliseconds=1)


def assert_opened(entry: LogEntry, auction: Auction, start: int | None = None) -> None:
    """Checks that an auction's first entry says what its row does, and nothing more. `start` is
    the starting price once a bid may have moved the row's price."""
    data = {
        "start": auction.current_price_cents if start is None else start,
        "starts": in_ms(auction.starts_at),
        "ends": in_ms(auction.ends_at),
        "seller": 0,
    }
    assert (entry.auction_id, entry.sequence, entry.kind, entry.data) == (
        auction.id,
        1,
        "opened",
        data,
    )
    assert entry.previous_fingerprint == FIRST_PREVIOUS
    # REQ-19: the body names the auction's lot.
    lot = lot_of(auction.id)
    assert entry.fingerprint == fingerprint(
        FIRST_PREVIOUS, body(lot=lot, seq=1, kind="opened", data=data)
    )
    # The row holds no part of a second that the log leaves out.
    assert auction.starts_at.microsecond % 1000 == 0


async def test_publishing_with_now_is_live_at_once(
    seller: Seller, db: AsyncSession
) -> None:
    before = await now(db)
    answer = await published(seller)
    after = await now(db)

    (auction,) = await auctions(db)
    assert auction.status == "live"
    assert before - timedelta(milliseconds=1) <= auction.starts_at <= after
    assert auction.ends_at - auction.starts_at == LENGTH
    assert (auction.current_price_cents, auction.bid_count) == (242_500, 0)
    (entry,) = await entries(db)
    assert_opened(entry, auction)

    listing = (await db.scalars(select(Listing))).one()
    assert (listing.status, listing.id) == ("published", auction.listing_id)
    assert listing.published_at is not None
    assert listing.lot_number is not None
    # Lower numbers are left for the sample data.
    assert listing.lot_number > 2000
    assert datetime.fromisoformat(answer.pop("starts_at")) == auction.starts_at
    assert answer == {
        "lot_number": listing.lot_number,
        "title": "Leica M6 Classic",
        "status": "live",
    }
    (bidder,) = (await db.scalars(select(AuctionBidder))).all()
    assert (bidder.auction_id, bidder.bidder_number, bidder.user_id) == (
        auction.id,
        0,
        listing.seller_id,
    )


async def test_each_listing_gets_its_own_lot_number(
    seller: Seller, client: AsyncClient, db: AsyncSession
) -> None:
    other = await ready(client, db, "Priya Raman")
    first, second = await published(seller), await published(other)
    assert first["lot_number"] != second["lot_number"]


async def test_a_later_start_is_scheduled_with_no_entry(
    seller: Seller, db: AsyncSession, sessions: Sessions
) -> None:
    start = await schedule(seller, db)
    (auction,) = await auctions(db)
    assert (auction.status, auction.starts_at) == ("scheduled", start)
    assert auction.ends_at == start + LENGTH
    # Its time has not come, so the worker leaves it.
    before = await every_row(db)
    await opening.open_due(sessions)
    assert await every_row(db) == before
    assert await entries(db) == []


async def test_the_worker_opens_it_within_a_second_of_its_start(
    seller: Seller, db: AsyncSession, sessions: Sessions
) -> None:
    start = await schedule(seller, db, timedelta(seconds=2))
    loop = asyncio.create_task(worker.keep_time(sessions))
    try:
        for _ in range(200):
            await asyncio.sleep(0.05)
            if (await auctions(db))[0].status == "live":
                break
        seen = await now(db)
    finally:
        loop.cancel()
    assert start <= seen < start + timedelta(seconds=1)
    (auction,) = await auctions(db)
    assert auction.status == "live"
    assert timedelta(milliseconds=-1) < auction.starts_at - start < timedelta(seconds=1)
    assert auction.ends_at - auction.starts_at == LENGTH
    (entry,) = await entries(db)
    assert_opened(entry, auction)


async def test_a_worker_that_was_down_opens_it_on_its_first_pass(
    seller: Seller, db: AsyncSession, sessions: Sessions
) -> None:
    await schedule(seller, db)
    await pass_the_start(db)
    before = await now(db)
    await opening.open_due(sessions)
    (auction,) = await auctions(db)
    assert auction.status == "live"
    # Bidders get the whole length, counted from when it really opened.
    assert auction.starts_at >= before - timedelta(milliseconds=1)
    assert auction.ends_at - auction.starts_at == LENGTH
    (entry,) = await entries(db)
    assert_opened(entry, auction)


async def test_publishing_again_gives_the_same_lot(
    seller: Seller, db: AsyncSession
) -> None:
    first = await published(seller)
    before = await every_row(db)
    assert await published(seller) == first
    assert await every_row(db) == before


@pytest.mark.parametrize("later", [False, True], ids=["now", "later"])
async def test_a_double_click_makes_one_auction(
    seller: Seller, db: AsyncSession, later: bool
) -> None:
    if later:
        start = await now(db) + timedelta(days=1)
        await seller.save(starts_at=start.isoformat())
    answers = await asyncio.gather(*(publish(seller) for _ in range(5)))
    assert [answer.status_code for answer in answers] == [200] * 5
    assert all(answer.json() == answers[0].json() for answer in answers)
    assert len(await auctions(db)) == 1
    assert len(await entries(db)) == (0 if later else 1)


async def test_two_workers_open_it_once(
    seller: Seller, db: AsyncSession, sessions: Sessions
) -> None:
    await schedule(seller, db)
    await pass_the_start(db)
    await asyncio.gather(*(opening.open_due(sessions) for _ in range(5)))
    (auction,) = await auctions(db)
    (entry,) = await entries(db)
    assert_opened(entry, auction)
    before = await every_row(db)
    await opening.open_due(sessions)
    assert await every_row(db) == before


async def test_a_worker_passes_over_an_auction_another_one_holds(
    seller: Seller, db: AsyncSession, sessions: Sessions
) -> None:
    await schedule(seller, db)
    await pass_the_start(db)
    async with sessions() as holder:
        await holder.execute(select(Auction).with_for_update())
        async with asyncio.timeout(5):
            await opening.open_due(sessions)
        assert await entries(db) == []
    await opening.open_due(sessions)
    assert len(await entries(db)) == 1


async def test_one_failed_opening_does_not_stop_the_others(
    seller: Seller,
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
) -> None:
    await schedule(seller, db)
    await schedule(await ready(client, db, "Priya Raman"), db)
    await pass_the_start(db)
    bad, good = await auctions(db)
    # More than the log can hold, so its entry is refused.
    bad.current_price_cents = 2**60
    await db.commit()
    with pytest.raises(ExceptionGroup):
        await opening.open_due(sessions)
    assert [each.status for each in await auctions(db)] == ["scheduled", "live"]
    assert [each.auction_id for each in await entries(db)] == [good.id]


async def test_a_start_that_passed_during_the_preview_is_refused(
    seller: Seller, db: AsyncSession
) -> None:
    start = await now(db) + timedelta(minutes=1)
    await seller.save(starts_at=start.isoformat())
    assert (await seller.preview()).status_code == 200
    await db.execute(update(Listing).values(starts_at=func.now()))
    await db.commit()

    before = await every_row(db)
    message = "Choose a time within the next 7 days."
    refused = await publish(seller)
    assert (refused.status_code, refused.json()) == (
        422,
        {
            "code": "draft_not_ready",
            "message": message,
            "fields": {"starts_at": message},
        },
    )
    assert await every_row(db) == before
    assert (await seller.read())["title"] == "Leica M6 Classic"


@pytest.mark.parametrize(
    ("state", "message"),
    [
        ("checking", "Wait until every photo is added."),
        ("refused", "Use JPEG, PNG or HEIC files up to 10 MB."),
    ],
)
async def test_a_photo_not_ready_is_refused(
    seller: Seller, db: AsyncSession, state: str, message: str
) -> None:
    await add_photo(db, seller.draft, 2, state)
    before = await every_row(db)
    refused = await publish(seller)
    assert (refused.status_code, refused.json()["fields"]) == (422, {"photos": message})
    assert await every_row(db) == before
    assert len((await seller.read())["photos"]) == 2


async def test_a_draft_with_gaps_is_refused(seller: Seller, db: AsyncSession) -> None:
    await seller.save(title=None, length_days=None)
    before = await every_row(db)
    refused = await publish(seller)
    assert refused.status_code == 422
    assert list(refused.json()["fields"]) == ["title", "length_days"]
    assert await every_row(db) == before


async def test_nobody_else_can_publish_it(
    seller: Seller, client: AsyncClient, db: AsyncSession
) -> None:
    priya = await seller_for(client, db, await add_user(db, "Priya Raman"))
    priya.draft = seller.draft
    before = await every_row(db)
    refused = await publish(priya)
    assert (refused.status_code, refused.json()) == NOT_FOUND
    for left_out in ("Cookie", "X-CSRF-Token", "Origin"):
        headers = {
            name: value for name, value in seller.headers.items() if name != left_out
        }
        client.cookies.clear()
        refused = await client.post(f"{seller.path}/publish", headers=headers)
        assert refused.status_code in (401, 403)
    assert await every_row(db) == before

    # Nor learn about it once it is published.
    await published(seller)
    refused = await publish(priya)
    assert (refused.status_code, refused.json()) == NOT_FOUND


@pytest.mark.parametrize(
    ("column", "value", "code"),
    [
        ("email_confirmed_at", None, "email_not_confirmed"),
        ("suspended_at", func.now(), "account_suspended"),
    ],
)
async def test_an_unconfirmed_or_suspended_seller_is_refused(
    seller: Seller, db: AsyncSession, column: str, value: object, code: str
) -> None:
    await db.execute(update(User).values({column: value}))
    await db.commit()
    before = await every_row(db)
    refused = await publish(seller)
    assert (refused.status_code, refused.json()["code"]) == (403, code)
    assert await every_row(db) == before


def minutes(days: int = 0, hours: int = 0, minutes: float = 0) -> float:
    return (days * 24 + hours) * 60 + minutes


# The mockup's catalog, in its order: the title, the category and the time left.
LIVE = [
    ("1971 Rolex Submariner 1680", "Watches", minutes(0, 0, 12.5)),
    ("Eames lounge chair and ottoman", "Design", minutes(0, 0, 48 + 5 / 60)),
    ("1989 Porsche 911 Turbo", "Cars", minutes(0, 3, 20)),
    ("Leica M6 Classic", "Cameras", minutes(0, 5, 41)),
    ("1964 Gibson ES-335", "Music", minutes(0, 9, 12)),
    ("Hasselblad 500C/M", "Cameras", minutes(0, 14, 55)),
    (
        "1958 Hans Wegner Papa Bear chair and ottoman in the original wool",
        "Design",
        minutes(1, 2),
    ),
    ("Omega Speedmaster Professional", "Watches", minutes(1, 9)),
    ("Braun T3 pocket radio", "Music", minutes(2, 4)),
    ("1974 Colnago Super road bike", "Other", minutes(3, 1)),
    ("Noguchi Akari floor lamp", "Design", minutes(4, 6)),
    ("Signed abstract screen print, 1969", "Design", minutes(5, 20)),
]


async def test_the_sample_data_has_the_mockups_lots(db: AsyncSession) -> None:
    began = await now(db)
    done = run("bin/sample-data", env=dict(os.environ))
    assert done.returncode == 0, done.stderr
    ended = await now(db)

    found = (
        await db.execute(
            select(Listing, Auction)
            .join(Auction, Auction.listing_id == Listing.id)
            # The closed sample lots are in tests/auctions/test_closing.py.
            .where(Auction.status.in_(("live", "scheduled")))
            .order_by(Auction.status, Auction.ends_at)
        )
    ).all()
    live = [(listing, auction) for listing, auction in found[:-1]]
    assert [(listing.title, listing.category) for listing, _ in live] == [
        (title, category) for title, category, _ in LIVE
    ]
    opened = [entry for entry in await entries(db) if entry.kind == "opened"]
    log = {entry.auction_id: entry for entry in opened}
    # The two closed lots opened too, before they closed.
    assert len(opened) == len(log) == len(LIVE) + 2
    for (listing, auction), (_, _, left) in zip(live, LIVE, strict=True):
        assert auction.status == "live"
        assert began + timedelta(minutes=left, seconds=-1) <= auction.ends_at
        assert auction.ends_at <= ended + timedelta(minutes=left)
        assert auction.ends_at - auction.starts_at == timedelta(
            days=listing.length_days
        )
        assert auction.starts_at < ended
        assert_opened(log[auction.id], auction, listing.starting_price_cents)

    masi, scheduled = found[-1]
    assert (masi.title, masi.lot_number) == ("1982 Masi Gran Criterium", 1312)
    assert (scheduled.status, scheduled.current_price_cents) == ("scheduled", 90_000)
    assert ended < scheduled.starts_at < ended + timedelta(days=7)

    lots = {listing.title: listing.lot_number for listing, _ in found}
    assert lots["1989 Porsche 911 Turbo"] == 1308
    assert lots["Leica M6 Classic"] == 1268
    # The numbers the app gives out start at 2001.
    assert max(lots.values()) < 2001

    before = await every_row(db)
    assert run("bin/sample-data", env=dict(os.environ)).returncode == 0
    assert await every_row(db) == before


async def test_the_sample_chair_and_print_are_as_the_mockup_shows_them(
    db: AsyncSession,
) -> None:
    assert run("bin/sample-data", env=dict(os.environ)).returncode == 0
    lots = {listing.title: listing for listing in await db.scalars(select(Listing))}
    chair = lots["Eames lounge chair and ottoman"]
    assert (chair.lot_number, chair.location) == (1291, "Chicago, IL")
    assert chair.description == (
        "Rosewood shells with the original black leather. One button replaced."
    )
    assert lots["Signed abstract screen print, 1969"].lot_number == 1302
    # The mockup shows no number for the Gibson, and gives these to other lots.
    taken = {1241, 1249, 1254, 1268, 1277, 1291, 1302, 1308, 1312}
    assert lots["1964 Gibson ES-335"].lot_number not in taken


async def test_the_sample_lots_have_the_mockups_sellers(db: AsyncSession) -> None:
    assert run("bin/sample-data", env=dict(os.environ)).returncode == 0
    rows = await db.execute(
        select(Listing.title, User.display_name, User.email).join(
            User, User.id == Listing.seller_id
        )
    )
    sellers = {title: (name, email) for title, name, email in rows}
    name, email = sellers.pop("Eames lounge chair and ottoman")
    assert (name, email) == (
        "Maximiliana Featherstonehaugh",
        "maximiliana.f@example.com",
    )
    # The mockup shows no email for this one.
    assert sellers.pop("1989 Porsche 911 Turbo")[0] == "Stuttgart Garage"
    # The mockup names Theo on the Leica, the Masi and the two closed lots, the Technics and the
    # lamp, and nobody on the others.
    assert len(sellers) == len(LIVE) - 1 + 2
    assert set(sellers.values()) == {("Theo Lindqvist", "theo@example.com")}


async def test_the_sample_photos_can_be_seen(db: AsyncSession) -> None:
    """The command runs before `bin/dev`, so nothing else was there to take the files."""
    assert run("bin/sample-data", env=dict(os.environ)).returncode == 0
    photos = (await db.scalars(select(ListingPhoto))).all()
    # The live lots, the Masi, and the closed Technics and lamp.
    assert len({photo.listing_id for photo in photos}) == len(LIVE) + 3
    storage = f"http://127.0.0.1:{port(2)}"
    with running("local"):
        wait_until(lambda: status(f"{storage}/healthz") == 200)
        async with httpx.AsyncClient() as browser:
            for photo in photos:
                for key in (photo.small_key, photo.medium_key, photo.large_key):
                    shown = await browser.get(
                        f"{os.environ['R2_PUBLIC_BASE_URL']}/{key}"
                    )
                    assert shown.status_code == 200
                    assert shown.content[8:12] == b"WEBP"


async def test_loading_again_stores_only_the_photo_files_that_are_missing(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The stand-in for R2 keeps its files where the computer may clear them."""
    connect, connections = boto3.session.Session.client, []

    def count(*arguments: Any, **options: Any) -> Any:
        connections.append(arguments)
        return connect(*arguments, **options)

    monkeypatch.setattr(boto3.session.Session, "client", count)
    with running("local"):
        wait_until(lambda: status(f"http://127.0.0.1:{port(2)}/healthz") == 200)
        await sample.main()
        files = {
            key: file_of(os.environ["R2_PUBLIC_BUCKET"], key)
            for photo in await db.scalars(select(ListingPhoto))
            for key in (photo.small_key, photo.medium_key, photo.large_key)
            if key
        }
        assert files
        keys = list(files)
        # All of them lost, then every other one.
        for lost, kept in ((keys, []), (keys[::2], keys[1::2])):
            for key in lost:
                files[key].unlink()
            for key in kept:
                os.utime(files[key], (0, 0))
            connections.clear()
            await sample.main()
            async with httpx.AsyncClient() as browser:
                for key in keys:
                    shown = await browser.get(
                        f"{os.environ['R2_PUBLIC_BASE_URL']}/{key}"
                    )
                    assert shown.status_code == 200
                    assert shown.content[8:12] == b"WEBP"
            # A file stored again would have the time it was written.
            assert [key for key in kept if files[key].stat().st_mtime] == []
            assert len(connections) == 1


async def test_the_sample_data_leaves_the_sellers_own_draft_alone(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lind")
    theo.email = "theo@example.com"
    await db.commit()
    seller = await seller_for(client, db, theo)
    await seller.start()
    await seller.save(title="My own words")
    before = await seller.read()
    assert run("bin/sample-data", env=dict(os.environ)).returncode == 0
    assert await seller.read() == before


async def test_the_sample_clock_sets_the_time_only_inside_its_block(
    db: AsyncSession,
) -> None:
    then = datetime(2026, 12, 1, 12, tzinfo=UTC)
    with clock.sample_time(then):
        assert await clock.db_now(db) == then
    assert await clock.db_now(db) > then


def test_the_sample_clock_refuses_production() -> None:
    code = (
        "from datetime import UTC, datetime\n"
        "from app.auctions.clock import sample_time\n"
        "with sample_time(datetime(2026, 12, 1, tzinfo=UTC)): print('set')"
    )
    env = {name: value for name, value in os.environ.items() if name != "APP_ENV"}
    del env["LOCAL_SERVICES_URL"]
    done = subprocess.run(
        [sys.executable, "-c", code],
        cwd=API,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert done.returncode != 0
    assert "only on a developer's computer" in done.stderr
    assert "set" not in done.stdout
