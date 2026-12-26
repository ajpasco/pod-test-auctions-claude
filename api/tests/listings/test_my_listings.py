"""Every listing a seller published (REQ-2 AC6)."""

import os
import time
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import opening
from app.db.models import Auction, Listing, ListingPhoto, Order, User
from tests.live import test_live
from tests.live.test_live import watching
from tests.support.accounts import add_user, sign_in
from tests.support.servers import port

pytestmark = pytest.mark.anyio

# An API copy in this process, for the live connection.
copy = test_live.copy

START = datetime(2026, 12, 20, 12, tzinfo=UTC)
LENGTH = timedelta(days=3)


async def publish(
    db: AsyncSession,
    seller: User,
    lot_number: int,
    status: str,
    price_cents: int = 900_00,
    bid_count: int = 0,
) -> Auction:
    """Adds a listing in this state. Each was published a minute after the one numbered before it."""
    listing = Listing(
        seller_id=seller.id,
        lot_number=lot_number,
        title=f"Lot {lot_number}",
        description="As new.",
        category="Cameras",
        location="Boulder, CO",
        starting_price_cents=100,
        length_days=LENGTH.days,
        status="published",
        published_at=START + timedelta(minutes=lot_number),
    )
    db.add(listing)
    await db.flush()
    # Added last photo first, so only the position says which one is first.
    for position in (2, 1):
        small, medium, large = (
            f"photos/{lot_number}-{position}/{width}.webp" for width in (400, 800, 1600)
        )
        db.add(
            ListingPhoto(
                listing_id=listing.id,
                position=position,
                upload_key=f"uploads/{lot_number}-{position}",
                checked_at=START,
                small_key=small,
                medium_key=medium,
                large_key=large,
            )
        )
        await db.flush()
    auction = Auction(
        listing_id=listing.id,
        status=status,
        starts_at=START,
        ends_at=START + LENGTH,
        current_price_cents=price_cents,
        bid_count=bid_count,
    )
    db.add(auction)
    await db.commit()
    return auction


async def listings_of(
    client: AsyncClient, db: AsyncSession, user: User
) -> list[dict[str, Any]]:
    response = await client.get("/api/my-listings", headers=await sign_in(db, user))
    assert response.status_code == 200, response.text
    listings: list[dict[str, Any]] = response.json()["listings"]
    return listings


async def test_each_status_shows_its_own_price_and_bid_count(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    priya = await add_user(db, "Priya Raman")
    await publish(db, theo, 1, "cancelled", 60_00)
    await publish(db, theo, 2, "unsold", 45_00)
    sold = await publish(db, theo, 3, "sold", 780_00, 9)
    await publish(db, theo, 4, "scheduled", 900_00)
    await publish(db, theo, 5, "live", 2_875_00, 19)
    order = Order(
        auction_id=sold.id,
        buyer_id=priya.id,
        seller_id=theo.id,
        final_price_cents=780_00,
        fee_cents=39_00,
        seller_amount_cents=741_00,
        status="paid",
        pay_by_at=START + LENGTH,
    )
    db.add(order)
    await db.commit()

    listings = await listings_of(client, db, theo)
    # The newest is first.
    assert [
        (each["lot_number"], each["status"], each["price_cents"], each["bid_count"])
        for each in listings
    ] == [
        (5, "live", 2_875_00, 19),
        (4, "scheduled", 900_00, 0),
        (3, "sold", 780_00, 9),
        (2, "unsold", 45_00, 0),
        (1, "cancelled", 60_00, 0),
    ]
    assert [(each["order_id"], each["order_status"]) for each in listings] == [
        (None, None),
        (None, None),
        (order.id, "paid"),
        (None, None),
        (None, None),
    ]


async def test_a_listing_has_its_title_first_photo_and_times(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    auction = await publish(db, theo, 7, "live")
    (listing,) = await listings_of(client, db, theo)
    assert (listing["id"], listing["title"]) == (auction.listing_id, "Lot 7")
    base = os.environ["R2_PUBLIC_BASE_URL"]
    assert listing["photo"] == {
        "small_url": f"{base}/photos/7-1/400.webp",
        "medium_url": f"{base}/photos/7-1/800.webp",
        "large_url": f"{base}/photos/7-1/1600.webp",
    }
    assert datetime.fromisoformat(listing["starts_at"]) == START
    assert datetime.fromisoformat(listing["ends_at"]) == START + LENGTH


@pytest.mark.parametrize(
    ("status", "bid_count", "can_change"),
    [
        ("scheduled", 0, True),
        ("live", 0, True),
        ("live", 1, False),
        ("sold", 1, False),
        ("unsold", 0, False),
        ("cancelled", 0, False),
    ],
)
async def test_a_listing_can_change_until_its_first_bid(
    client: AsyncClient,
    db: AsyncSession,
    status: str,
    bid_count: int,
    can_change: bool,
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    await publish(db, theo, 1, status, bid_count=bid_count)
    (listing,) = await listings_of(client, db, theo)
    assert listing["can_change"] is can_change


async def test_a_new_account_has_none(client: AsyncClient, db: AsyncSession) -> None:
    assert await listings_of(client, db, await add_user(db, "Theo Lindqvist")) == []


async def test_a_draft_is_not_listed(client: AsyncClient, db: AsyncSession) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    db.add(Listing(seller_id=theo.id, title="Minolta CLE"))
    await db.commit()
    assert await listings_of(client, db, theo) == []


async def test_each_account_gets_only_its_own(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    priya = await add_user(db, "Priya Raman")
    dana = await add_user(db, "Dana Whitfield")
    dana.is_admin = True
    await publish(db, theo, 1, "live")
    await publish(db, priya, 2, "live")
    assert [each["lot_number"] for each in await listings_of(client, db, theo)] == [1]
    assert [each["lot_number"] for each in await listings_of(client, db, priya)] == [2]
    assert await listings_of(client, db, dana) == []


async def test_a_visitor_is_asked_to_sign_in(
    client: AsyncClient, db: AsyncSession
) -> None:
    await publish(db, await add_user(db, "Theo Lindqvist"), 1, "live")
    response = await client.get("/api/my-listings")
    assert (response.status_code, response.json()["code"]) == (401, "not_signed_in")


# STR-63: 24 a page (REQ-21 AC2), every listing without `page` for one release (REQ-21 AC3),
# and a lot that opens tells open pages so (BUG-128).


async def listings_page(
    client: AsyncClient, db: AsyncSession, user: User, page: int
) -> dict[str, Any]:
    response = await client.get(
        "/api/my-listings", headers=await sign_in(db, user), params={"page": page}
    )
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def lot_numbers(listings: list[dict[str, Any]]) -> list[int]:
    return [each["lot_number"] for each in listings]


async def thirty_listings(db: AsyncSession, seller: User) -> None:
    for number in range(1, 31):
        await publish(db, seller, number, "live")


# Newest first: lot 30 was published last.
NEWEST_FIRST = list(range(30, 0, -1))


async def test_30_listings_make_24_on_the_first_page_and_6_on_the_next(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    await thirty_listings(db, theo)
    first = await listings_page(client, db, theo, 1)
    second = await listings_page(client, db, theo, 2)
    assert (first["page"], first["pages"], first["total"]) == (1, 2, 30)
    assert (second["page"], second["pages"], second["total"]) == (2, 2, 30)
    assert lot_numbers(first["listings"]) == NEWEST_FIRST[:24]
    assert lot_numbers(second["listings"]) == NEWEST_FIRST[24:]


async def test_without_a_page_every_listing_is_there(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    await thirty_listings(db, theo)
    assert lot_numbers(await listings_of(client, db, theo)) == NEWEST_FIRST


async def test_a_page_past_the_last_is_empty_with_the_right_total(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    await thirty_listings(db, theo)
    past = await listings_page(client, db, theo, 3)
    assert (past["listings"], past["page"], past["pages"], past["total"]) == (
        [],
        3,
        2,
        30,
    )


async def test_a_page_counts_only_the_sellers_own_listings(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    priya = await add_user(db, "Priya Raman")
    await thirty_listings(db, theo)
    await publish(db, priya, 31, "live")
    mine = await listings_page(client, db, priya, 1)
    assert (lot_numbers(mine["listings"]), mine["total"], mine["pages"]) == (
        [31],
        1,
        1,
    )


async def test_a_listing_that_opens_tells_a_page_following_it_within_a_second(
    copy: FastAPI, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    # Its start has passed, so the worker's next turn opens it.
    auction = await publish(db, theo, 7, "scheduled")
    async with watching(port(4), 7) as viewer:
        opened_at = time.monotonic()
        await opening.open(db, auction.id)
        await db.commit()
        message = await viewer.next()
        assert time.monotonic() - opened_at < 1
        assert (message["lot_number"], message["status"], message["bid_count"]) == (
            7,
            "live",
            0,
        )
