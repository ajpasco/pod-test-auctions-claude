"""Filtering and sorting the catalog (REQ-6 AC2, AC3, AC8)."""

from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Listing, User
from app.seed import sample
from tests.listings.test_browse import PATH, add_lot, browse, now, numbers
from tests.support.accounts import add_user

pytestmark = pytest.mark.anyio

WRONG_PRICES = "Enter a lowest price below the highest."


@pytest.fixture
async def seller(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lind")


async def lot(
    db: AsyncSession,
    seller: User,
    number: int,
    *,
    status: str = "live",
    ends_in: timedelta = timedelta(days=1),
    price: int = 100_00,
    bids: int = 0,
    category: str = "Cameras",
    started_ago: timedelta = timedelta(days=1),
) -> Auction:
    auction = await add_lot(db, seller, number, ends_in, status)
    starts_at = await now(db) - started_ago
    await db.execute(
        update(Auction)
        .where(Auction.id == auction.id)
        .values(current_price_cents=price, bid_count=bids, starts_at=starts_at)
    )
    await db.execute(
        update(Listing)
        .where(Listing.id == auction.listing_id)
        .values(category=category)
    )
    await db.commit()
    return auction


async def refused(client: AsyncClient, **params: object) -> dict[str, Any]:
    response = await client.get(
        PATH, params={name: str(value) for name, value in params.items()}
    )
    assert response.status_code == 422, response.text
    found: dict[str, Any] = response.json()
    return found


async def test_cameras_below_2600_leave_only_the_hasselblad(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The PRD's worked example (REQ-6 AC8)."""
    monkeypatch.setattr("app.seed.listings._store_photos", lambda settings: None)
    await sample.main()
    found = await browse(client, category="Cameras", highest_price_cents=2_600_00)
    assert [lot["title"] for lot in found["lots"]] == ["Hasselblad 500C/M"]
    assert found["total"] == 1
    # Both cameras without the bound.
    found = await browse(client, category="Cameras")
    assert sorted(numbers(found)) == [1268, 1306]


async def test_each_sort_orders_ties_the_same_way_every_time(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    # Lower numbers are added first. 2001 and 2002 tie on everything each sort looks at.
    base = await now(db)
    for number, price, bids, started, ends in (
        (2001, 500_00, 3, 5, 2),
        (2002, 500_00, 3, 5, 2),
        (2003, 100_00, 9, 1, 3),
        (2004, 900_00, 0, 9, 3),
    ):
        auction = await lot(db, seller, number, price=price, bids=bids)
        await db.execute(
            update(Auction)
            .where(Auction.id == auction.id)
            .values(
                starts_at=base - timedelta(hours=started),
                ends_at=base + timedelta(hours=ends),
            )
        )
    await db.commit()

    expected = {
        "ending_soon": [2001, 2002, 2003, 2004],
        "newest": [2003, 2001, 2002, 2004],
        "most_bids": [2003, 2001, 2002, 2004],
        "lowest_price": [2003, 2001, 2002, 2004],
        "highest_price": [2004, 2001, 2002, 2003],
    }
    for sort, order in expected.items():
        for _ in range(3):
            assert numbers(await browse(client, sort=sort)) == order, sort
    # Ending soon is the default.
    assert numbers(await browse(client)) == expected["ending_soon"]


async def test_each_show_value_lists_only_lots_of_that_status(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    db.add(Listing(seller_id=seller.id, title="A draft"))
    await lot(db, seller, 2001, ends_in=timedelta(minutes=30))
    await lot(db, seller, 2002, ends_in=timedelta(days=2))
    await lot(db, seller, 2003, status="scheduled", ends_in=timedelta(days=4))
    await lot(db, seller, 2004, status="sold", ends_in=timedelta(days=-1))
    await lot(db, seller, 2005, status="unsold", ends_in=timedelta(days=-2))
    await lot(db, seller, 2006, status="cancelled", ends_in=timedelta(days=1))
    shown = {
        show: (
            sorted(numbers(found)),
            found["total"],
            {x["status"] for x in found["lots"]},
        )
        for show in ("live", "ending_soon", "scheduled", "closed")
        for found in [await browse(client, show=show)]
    }
    assert shown == {
        "live": ([2001, 2002], 2, {"live"}),
        "ending_soon": ([2001], 1, {"live"}),
        "scheduled": ([2003], 1, {"scheduled"}),
        "closed": ([2004, 2005, 2006], 3, {"sold", "unsold", "cancelled"}),
    }


async def test_ending_soon_is_within_the_hour(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await lot(db, seller, 2001, ends_in=timedelta(minutes=60))
    await lot(db, seller, 2002, ends_in=timedelta(minutes=61))
    # Ended, and not closed by the worker yet.
    await lot(db, seller, 2003, ends_in=timedelta(seconds=-1))
    assert numbers(await browse(client, show="ending_soon")) == [2001]
    assert numbers(await browse(client, show="live")) == [2001, 2002]


async def test_filters_combine(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await lot(db, seller, 2001, price=500_00, category="Cameras")
    await lot(db, seller, 2002, price=500_00, category="Watches")
    await lot(db, seller, 2003, price=5_000_00, category="Cameras")
    await lot(db, seller, 2004, price=500_00, category="Cameras", status="scheduled")
    await lot(
        db,
        seller,
        2005,
        price=500_00,
        category="Cameras",
        ends_in=timedelta(minutes=30),
    )
    found = await browse(
        client,
        show="live",
        category="Cameras",
        lowest_price_cents=100_00,
        highest_price_cents=1_000_00,
        sort="lowest_price",
    )
    assert numbers(found) == [2001, 2005]
    found = await browse(
        client, show="ending_soon", category="Cameras", highest_price_cents=1_000_00
    )
    assert numbers(found) == [2005]
    found = await browse(
        client, show="scheduled", category="Cameras", lowest_price_cents=500_00
    )
    assert numbers(found) == [2004]


async def test_a_lowest_equal_to_the_highest_gives_lots_at_that_price(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    for number, price in ((2001, 2_599_99), (2002, 2_600_00), (2003, 2_600_01)):
        await lot(db, seller, number, price=price)
    found = await browse(
        client, lowest_price_cents=2_600_00, highest_price_cents=2_600_00
    )
    assert numbers(found) == [2002]


async def test_wrong_price_bounds_are_refused_with_the_prds_message(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await lot(db, seller, 2001)
    for params in (
        {"lowest_price_cents": 3_000_00, "highest_price_cents": 2_600_00},
        {"lowest_price_cents": "abc"},
        {"highest_price_cents": "abc"},
        {"lowest_price_cents": -1},
        {"lowest_price_cents": "abc", "highest_price_cents": 2_600_00},
    ):
        answer = await refused(client, **params)
        assert answer["message"] == WRONG_PRICES, params
        assert "abc" not in str(answer)


async def test_filters_keep_to_their_page(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    for number in range(2001, 2031):
        await lot(
            db,
            seller,
            number,
            category="Cameras",
            ends_in=timedelta(days=1, minutes=number - 2000),
        )
    await lot(db, seller, 2050, category="Watches")
    first = await browse(client, category="Cameras")
    second = await browse(client, category="Cameras", page=2)
    assert (first["total"], first["pages"], second["page"]) == (30, 2, 2)
    assert numbers(first) + numbers(second) == list(range(2001, 2031))


async def test_search_is_not_built_yet(client: AsyncClient) -> None:
    """STR-19 brings it. Until then it is refused, not ignored."""
    response = await client.get(PATH, params={"search": "Leica", "show": "closed"})
    assert (response.status_code, response.json()["code"]) == (501, "not_available")
