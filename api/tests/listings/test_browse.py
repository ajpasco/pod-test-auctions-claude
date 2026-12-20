"""Browsing live auctions (REQ-6 AC4, AC6)."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, AuctionBidder, Bid, Listing, ListingPhoto, User
from app.seed import sample
from app.settings import get_settings
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

PATH = "/api/lots"


@pytest.fixture
async def seller(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lind")


async def now(db: AsyncSession) -> datetime:
    time = await db.scalar(select(func.clock_timestamp()))
    assert time
    return time


async def add_lot(
    db: AsyncSession,
    seller: User,
    number: int,
    ends_in: timedelta = timedelta(days=1),
    status: str = "live",
    title: str = "Leica M6 Classic",
) -> Auction:
    """A published lot with two photos, whose first is not the first one added."""
    ends_at = await now(db) + ends_in
    listing = Listing(
        seller_id=seller.id,
        lot_number=number,
        title=title,
        description="1986 body in black chrome.",
        category="Cameras",
        location="Minneapolis, MN",
        starting_price_cents=2_425_00,
        length_days=3,
        status="published",
        published_at=func.now(),
    )
    db.add(listing)
    await db.flush()
    for position in (3, 2):
        small, medium, large = (
            f"photos/{number}-{position}/{width}.webp" for width in (400, 800, 1600)
        )
        db.add(
            ListingPhoto(
                listing_id=listing.id,
                position=position,
                upload_key=f"uploads/private-{number}-{position}",
                small_key=small,
                medium_key=medium,
                large_key=large,
                checked_at=func.now(),
            )
        )
        await db.flush()
    auction = Auction(
        listing_id=listing.id,
        status=status,
        starts_at=ends_at - timedelta(days=3),
        ends_at=ends_at,
        current_price_cents=2_425_00,
    )
    db.add(auction)
    await db.commit()
    return auction


async def browse(
    client: AsyncClient, headers: dict[str, str] | None = None, **params: object
) -> dict[str, Any]:
    response = await client.get(
        PATH,
        headers=headers,
        params={name: str(value) for name, value in params.items()},
    )
    assert response.status_code == 200, response.text
    found: dict[str, Any] = response.json()
    return found


def numbers(found: dict[str, Any]) -> list[int]:
    return [lot["lot_number"] for lot in found["lots"]]


async def test_the_sample_lots_are_listed_ending_soonest_first(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The photos need a server of their own, and this test looks at none.
    monkeypatch.setattr("app.seed.listings._store_photos", lambda settings: None)
    await sample.main()
    found = await browse(client)
    assert numbers(found) == [
        1304, 1291, 1308, 1268, 1305, 1306, 1301, 1303, 1309, 1307, 1310, 1302,
    ]  # fmt: skip
    assert (found["total"], found["page"], found["pages"]) == (12, 1, 1)


async def test_24_lots_fill_a_page_and_the_25th_starts_another(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    # The later the number, the sooner it ends.
    for number in range(2001, 2025):
        await add_lot(db, seller, number, timedelta(days=2, minutes=-number))
    found = await browse(client)
    soonest_first = list(range(2024, 2000, -1))
    assert numbers(found) == soonest_first
    assert (found["total"], found["page"], found["pages"]) == (24, 1, 1)

    await add_lot(db, seller, 2025, timedelta(days=2))
    for asked, page, shown in (
        (1, 1, soonest_first),
        (2, 2, [2025]),
        (3, 2, [2025]),
        (1_000_001, 2, [2025]),
        (0, 1, soonest_first),
        (-1, 1, soonest_first),
        ("x", 1, soonest_first),
        ("", 1, soonest_first),
    ):
        found = await browse(client, page=asked)
        assert (found["page"], found["pages"], found["total"]) == (page, 2, 25), asked
        assert numbers(found) == shown, asked


async def test_lots_that_end_together_keep_one_order(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    for number in range(2001, 2027):
        await add_lot(db, seller, number)
    await db.execute(update(Auction).values(ends_at=await now(db) + timedelta(days=1)))
    await db.commit()
    pages = [numbers(await browse(client, page=page)) for page in (1, 2)]
    assert pages == [list(range(2001, 2025)), [2025, 2026]]


async def test_only_live_lots_are_listed(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    db.add(Listing(seller_id=seller.id, title="A draft"))
    for number, status in enumerate(
        ("scheduled", "sold", "unsold", "cancelled", "live"), 2001
    ):
        await add_lot(db, seller, number, status=status)
    # It has ended, and the worker has not closed it yet.
    await add_lot(db, seller, 2006, timedelta(seconds=-1))
    found = await browse(client)
    assert numbers(found) == [2005]
    assert found["total"] == 1


async def test_with_no_live_lots_there_is_one_empty_page(client: AsyncClient) -> None:
    for page in (1, 2):
        found = await browse(client, page=page)
        assert (found["lots"], found["total"]) == ([], 0)
        assert (found["page"], found["pages"]) == (1, 1)


async def test_the_answer_has_the_databases_time(
    client: AsyncClient, db: AsyncSession
) -> None:
    before = await now(db)
    told = datetime.fromisoformat((await browse(client))["now"])
    # The answer holds whole milliseconds.
    assert before - timedelta(milliseconds=1) <= told <= await now(db)


async def test_a_lot_says_nothing_private(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    auction = await add_lot(db, seller, 2001)
    priya = await add_user(db, "Priya Raman")
    for number, user in ((0, seller), (1, priya)):
        db.add(
            AuctionBidder(auction_id=auction.id, bidder_number=number, user_id=user.id)
        )
    await db.flush()
    bid = Bid(
        auction_id=auction.id,
        bidder_number=1,
        maximum_cents=7_654_321,
        sequence=1,
        client_token="6f0e3b5a-52a6-4a55-9d0c-0c8f3c1f1d11",
        receipt_code="1-4b19e7e99b7c",
        accepted_at=func.now(),
    )
    db.add(bid)
    await db.flush()
    auction.leading_bid_id = bid.id
    auction.bid_count = 1
    await db.commit()
    await db.refresh(auction)

    base = get_settings().r2_public_base_url
    expected = {
        "auction_id": auction.id,
        "lot_number": 2001,
        "title": "Leica M6 Classic",
        "status": "live",
        # The first by position.
        "photo": {
            "small_url": f"{base}/photos/2001-2/400.webp",
            "medium_url": f"{base}/photos/2001-2/800.webp",
            "large_url": f"{base}/photos/2001-2/1600.webp",
        },
        "price_cents": 2_425_00,
        "bid_count": 1,
        "is_watched": False,
    }
    # The leader is told no more than a visitor.
    for headers in (None, await sign_in(db, priya), await sign_in(db, seller)):
        found = await browse(client, headers)
        assert set(found) == {"page", "pages", "total", "now", "lots"}
        (lot,) = found["lots"]
        assert datetime.fromisoformat(lot.pop("starts_at")) == auction.starts_at
        assert datetime.fromisoformat(lot.pop("ends_at")) == auction.ends_at
        assert lot == expected


async def test_a_view_that_is_not_built_yet_is_refused(client: AsyncClient) -> None:
    """Rather than answered with live lots, as if they were what was asked for."""
    for params in ({"show": "closed"}, {"sort": "newest"}, {"search": "Leica"}):
        response = await client.get(PATH, params=params)
        assert (response.status_code, response.json()["code"]) == (501, "not_available")
