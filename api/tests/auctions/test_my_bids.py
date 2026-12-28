"""My bids: every lot the person bid on, where they stand, their own maximum and the price
(REQ-7 AC5, AC6)."""

import time
from datetime import datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import select

from app.auctions import bidding, closing, scheduling
from app.db import models
from app.db.models import Auction, Listing, ListingPhoto, User
from app.settings import get_settings
from tests.auctions.test_extension import ends_in
from tests.live import test_live
from tests.live.test_own_status import NOTICES, page, ticket_for, until
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

# An API copy in this process, for the live connection.
copy = test_live.copy


async def publish(db: AsyncSession, seller: User, number: int) -> Auction:
    """A published, live lot with one photo and a starting price of $100."""
    listing = Listing(
        seller_id=seller.id,
        lot_number=number,
        title=f"Lot {number}",
        description="A test lot.",
        category="Cameras",
        location="Minneapolis, MN",
        starting_price_cents=100_00,
        length_days=3,
        status="published",
        published_at=func.now(),
    )
    db.add(listing)
    await db.flush()
    small, medium, large = (
        f"photos/{number}/{width}.webp" for width in (400, 800, 1600)
    )
    db.add(
        ListingPhoto(
            listing_id=listing.id,
            position=1,
            upload_key=f"uploads/{number}",
            small_key=small,
            medium_key=medium,
            large_key=large,
            checked_at=func.now(),
        )
    )
    auction = await scheduling.schedule(db, listing)
    await db.commit()
    return auction


async def bid(db: AsyncSession, auction: Auction, user: User, cents: int) -> None:
    await bidding.place(db, auction.id, user.id, cents, uuid4())
    await db.commit()


async def close_now(db: AsyncSession, auction: Auction) -> None:
    """Ends the auction a moment ago and closes it, as the worker would."""
    await ends_in(db, auction.id, -timedelta(seconds=1))
    await closing.close(db, auction.id)
    await db.commit()


async def cancel(db: AsyncSession, auction: Auction) -> None:
    await db.execute(
        update(Auction).where(Auction.id == auction.id).values(status="cancelled")
    )
    await db.commit()


async def my_bids(
    client: AsyncClient, db: AsyncSession, user: User
) -> list[dict[str, Any]]:
    response = await client.get("/api/my-bids", headers=await sign_in(db, user))
    assert response.status_code == 200, response.text
    found: list[dict[str, Any]] = response.json()["bids"]
    return found


def by_lot(found: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    return {each["lot_number"]: each for each in found}


@pytest.fixture
async def theo(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_user(db, "Priya Raman")


@pytest.fixture
async def sam(db: AsyncSession) -> User:
    return await add_user(db, "Sam Ortiz")


async def test_one_lot_in_each_of_the_five_states_has_its_label_price_and_maximum(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, sam: User
) -> None:
    leading = await publish(db, theo, 3001)
    await bid(db, leading, priya, 120_00)

    outbid = await publish(db, theo, 3002)
    await bid(db, outbid, priya, 120_00)
    await bid(db, outbid, sam, 130_00)

    won = await publish(db, theo, 3003)
    await bid(db, won, sam, 120_00)
    await bid(db, won, priya, 150_00)
    await close_now(db, won)

    lost = await publish(db, theo, 3004)
    await bid(db, lost, priya, 110_00)
    await bid(db, lost, sam, 200_00)
    await close_now(db, lost)

    cancelled = await publish(db, theo, 3005)
    await bid(db, cancelled, priya, 305_00)
    await cancel(db, cancelled)

    found = by_lot(await my_bids(client, db, priya))
    assert {
        number: (each["standing"], each["price_cents"], each["maximum_cents"])
        for number, each in found.items()
    } == {
        # Alone, Priya leads at the starting price.
        3001: ("leading", 100_00, 120_00),
        # Sam leads at one $5 increment over Priya's $120.
        3002: ("outbid", 125_00, 120_00),
        3003: ("won", 125_00, 150_00),
        3004: ("lost", 115_00, 110_00),
        3005: ("cancelled", 100_00, 305_00),
    }


async def test_each_lot_has_its_title_photo_auction_and_end(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    auction = await publish(db, theo, 3001)
    await bid(db, auction, priya, 120_00)
    (mine,) = await my_bids(client, db, priya)
    base = get_settings().r2_public_base_url
    assert mine["auction_id"] == auction.id
    assert mine["title"] == "Lot 3001"
    assert mine["photo"] == {
        "small_url": f"{base}/photos/3001/400.webp",
        "medium_url": f"{base}/photos/3001/800.webp",
        "large_url": f"{base}/photos/3001/1600.webp",
    }
    assert datetime.fromisoformat(mine["ends_at"]) == auction.ends_at
    # The link from a won lot to its order comes with STR-43.
    assert mine["order_id"] is None


async def test_three_bids_on_one_lot_make_one_row_with_the_highest_maximum(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, sam: User
) -> None:
    auction = await publish(db, theo, 3001)
    await bid(db, auction, priya, 110_00)
    await bid(db, auction, sam, 130_00)
    await bid(db, auction, priya, 140_00)
    # The leader raises their own maximum.
    await bid(db, auction, priya, 200_00)
    (mine,) = await my_bids(client, db, priya)
    assert (mine["lot_number"], mine["standing"], mine["maximum_cents"]) == (
        3001,
        "leading",
        200_00,
    )
    assert mine["price_cents"] == 135_00


async def test_being_outbid_changes_leading_to_outbid(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, sam: User
) -> None:
    auction = await publish(db, theo, 3001)
    await bid(db, auction, priya, 120_00)
    assert [each["standing"] for each in await my_bids(client, db, priya)] == [
        "leading"
    ]
    await bid(db, auction, sam, 150_00)
    (mine,) = await my_bids(client, db, priya)
    assert (mine["standing"], mine["price_cents"]) == ("outbid", 125_00)


async def test_the_close_makes_the_leader_won_and_the_others_lost(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, sam: User
) -> None:
    auction = await publish(db, theo, 3001)
    await bid(db, auction, priya, 120_00)
    await bid(db, auction, sam, 150_00)
    await close_now(db, auction)
    assert [each["standing"] for each in await my_bids(client, db, sam)] == ["won"]
    assert [each["standing"] for each in await my_bids(client, db, priya)] == ["lost"]


async def test_equal_maximums_make_the_earlier_bidder_won(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, sam: User
) -> None:
    auction = await publish(db, theo, 3001)
    await bid(db, auction, priya, 150_00)
    await bid(db, auction, sam, 150_00)
    await close_now(db, auction)
    assert [each["standing"] for each in await my_bids(client, db, priya)] == ["won"]
    assert [each["standing"] for each in await my_bids(client, db, sam)] == ["lost"]


async def test_live_lots_come_first_ending_soonest(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    later = await publish(db, theo, 3001)
    closed = await publish(db, theo, 3002)
    sooner = await publish(db, theo, 3003)
    for auction in (later, closed, sooner):
        await bid(db, auction, priya, 120_00)
    await ends_in(db, later.id, timedelta(hours=3))
    await ends_in(db, sooner.id, timedelta(minutes=44))
    await close_now(db, closed)
    assert [each["lot_number"] for each in await my_bids(client, db, priya)] == [
        3003,
        3001,
        3002,
    ]


async def test_no_bids_gives_an_empty_list(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    # Theo's own lot is not one he bid on.
    await publish(db, theo, 3001)
    assert await my_bids(client, db, priya) == []
    assert await my_bids(client, db, theo) == []


async def test_each_account_gets_only_its_own_bids(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, sam: User
) -> None:
    shared = await publish(db, theo, 3001)
    only_sam = await publish(db, theo, 3002)
    await bid(db, shared, priya, 120_00)
    await bid(db, shared, sam, 150_00)
    await bid(db, only_sam, sam, 300_00)

    priyas = await my_bids(client, db, priya)
    assert [
        (each["lot_number"], each["standing"], each["maximum_cents"]) for each in priyas
    ] == [(3001, "outbid", 120_00)]
    sams = by_lot(await my_bids(client, db, sam))
    assert {
        number: (each["standing"], each["maximum_cents"])
        for number, each in sams.items()
    } == {3001: ("leading", 150_00), 3002: ("leading", 300_00)}


async def test_a_visitor_is_asked_to_sign_in(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    await bid(db, await publish(db, theo, 3001), priya, 120_00)
    response = await client.get("/api/my-bids")
    assert (response.status_code, response.json()["code"]) == (401, "not_signed_in")
    assert "bids" not in response.json()


# STR-63: 24 a page (REQ-21 AC2), every lot without `page` for one release (REQ-21 AC3), and live
# standing for the 100 ending soonest (REQ-21 AC5).


async def bids_page(
    client: AsyncClient, db: AsyncSession, user: User, number: int
) -> dict[str, Any]:
    response = await client.get(
        "/api/my-bids", headers=await sign_in(db, user), params={"page": number}
    )
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def lots(found: list[dict[str, Any]]) -> list[int]:
    return [each["lot_number"] for each in found]


async def bid_on_many(
    db: AsyncSession, seller: User, bidder: User, count: int
) -> list[int]:
    """`count` live lots the bidder leads, each ending a minute after the one before. Returns
    their numbers, ending soonest first."""
    numbers = [5000 + n for n in range(1, count + 1)]
    for n, number in enumerate(numbers, start=1):
        auction = await publish(db, seller, number)
        await bid(db, auction, bidder, 120_00)
        # Placed long ago, as far as the limit of 20 bids a minute counts.
        await db.execute(
            update(models.Bid)
            .where(models.Bid.auction_id == auction.id)
            .values(accepted_at=models.Bid.accepted_at - timedelta(minutes=2))
        )
        await ends_in(db, auction.id, timedelta(hours=1, minutes=n))
    return numbers


async def test_30_lots_make_24_on_the_first_page_and_6_on_the_next(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    numbers = await bid_on_many(db, theo, priya, 30)
    first = await bids_page(client, db, priya, 1)
    second = await bids_page(client, db, priya, 2)
    assert (first["page"], first["pages"], first["total"]) == (1, 2, 30)
    assert (second["page"], second["pages"], second["total"]) == (2, 2, 30)
    assert lots(first["bids"]) == numbers[:24]
    assert lots(second["bids"]) == numbers[24:]


async def test_without_a_page_every_lot_is_there(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    numbers = await bid_on_many(db, theo, priya, 30)
    assert lots(await my_bids(client, db, priya)) == numbers


async def test_a_page_past_the_last_is_empty_with_the_right_total(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User
) -> None:
    await bid_on_many(db, theo, priya, 30)
    past = await bids_page(client, db, priya, 3)
    assert (past["bids"], past["page"], past["pages"], past["total"]) == ([], 3, 2, 30)


async def test_a_page_counts_only_this_accounts_lots(
    client: AsyncClient, db: AsyncSession, theo: User, priya: User, sam: User
) -> None:
    await bid_on_many(db, theo, priya, 30)
    await bid(db, await publish(db, theo, 3001), sam, 120_00)
    mine = await bids_page(client, db, sam, 1)
    assert (lots(mine["bids"]), mine["total"], mine["pages"]) == ([3001], 1, 1)


async def test_a_bidder_with_101_live_lots_hears_about_the_100_ending_soonest(
    copy: FastAPI,
    client: AsyncClient,
    db: AsyncSession,
    theo: User,
    priya: User,
    sam: User,
) -> None:
    numbers = await bid_on_many(db, theo, priya, 101)
    async with page(await ticket_for(client, db, priya)) as viewer:
        heard: set[int] = set()
        end = time.monotonic() + 5
        while len(heard) < 100 and (left := end - time.monotonic()) > 0:
            message = await viewer.next(left)
            assert message.get("standing") == "leading"
            heard.add(message["lot_number"])
        assert heard == set(numbers[:100])

        # Outbid on the one ending last: no lot message comes, as it is not followed. The bell's
        # sign for the new outbid notice does (STR-71).
        latest = (await lots_by_number(db))[numbers[100]]
        await bid(db, latest, sam, 200_00)
        assert [m for _, m in await viewer.all_for(0.5) if m != NOTICES] == []

        # Outbid on the one ending soonest: the notice comes within a second.
        soonest = (await lots_by_number(db))[numbers[0]]
        await bid(db, soonest, sam, 200_00)
        message = await until(viewer, numbers[0], "outbid")
        assert message["title"] == f"Lot {numbers[0]}"


async def lots_by_number(db: AsyncSession) -> dict[int, Auction]:
    rows = await db.execute(
        select(Listing.lot_number, Auction).join(
            Auction, Auction.listing_id == Listing.id
        )
    )
    return {number: auction for number, auction in rows if number is not None}
