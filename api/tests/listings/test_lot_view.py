"""Opening a lot (REQ-2 AC3 and AC5, REQ-3 AC2, AC5 and AC8, REQ-14 AC4, the privacy table)."""

from datetime import datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import bidding
from app.db.models import Auction, Listing, ListingPhoto, User
from app.listings import drafts
from app.settings import get_settings
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

LOT = 2001


@pytest.fixture
async def seller(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


async def now(db: AsyncSession) -> datetime:
    time = await db.scalar(select(func.clock_timestamp()))
    assert time
    return time


async def add_lot(
    db: AsyncSession, seller: User, starts_in: timedelta | None = None
) -> Auction:
    """Lot 2001, with a starting price of $80 and two photos, whose first is not the first added."""
    listing = Listing(
        seller_id=seller.id,
        title="Leica M6 Classic",
        description="1986 body in black chrome.\nMeter tested.",
        category="Cameras",
        location="Minneapolis, MN",
        starting_price_cents=80_00,
        length_days=3,
        starts_at=await now(db) + starts_in if starts_in else None,
    )
    db.add(listing)
    await db.flush()
    for position in (3, 2):
        small, medium, large = (
            f"photos/{position}/{width}.webp" for width in (400, 800, 1600)
        )
        db.add(
            ListingPhoto(
                listing_id=listing.id,
                position=position,
                upload_key=f"uploads/private-{position}",
                small_key=small,
                medium_key=medium,
                large_key=large,
                checked_at=func.now(),
            )
        )
        await db.flush()
    await drafts.publish(db, listing, {"ready"}, LOT)
    return (
        await db.scalars(select(Auction).where(Auction.listing_id == listing.id))
    ).one()


async def bid(db: AsyncSession, auction: Auction, user: User, cents: int) -> None:
    await bidding.place(db, auction.id, user.id, cents, uuid4())
    await db.commit()


async def read(
    client: AsyncClient, headers: dict[str, str] | None = None
) -> dict[str, Any]:
    response = await client.get(f"/api/lots/{LOT}", headers=headers)
    assert response.status_code == 200, response.text
    lot: dict[str, Any] = response.json()
    return lot


async def test_a_visitor_reads_a_live_lot_and_nothing_private(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction, await add_user(db, "Priya Raman"), 98_765_43)
    await bid(db, auction, await add_user(db, "Rival Person"), 99_00)
    before = await now(db)
    lot = await read(client)

    assert (
        before - timedelta(milliseconds=1)
        <= datetime.fromisoformat(lot.pop("now"))
        <= await now(db)
    )
    assert datetime.fromisoformat(lot.pop("starts_at")) == auction.starts_at
    assert datetime.fromisoformat(lot.pop("ends_at")) == auction.ends_at
    base = get_settings().r2_public_base_url
    first, second = (
        {
            "small_url": f"{base}/photos/{position}/400.webp",
            "medium_url": f"{base}/photos/{position}/800.webp",
            "large_url": f"{base}/photos/{position}/1600.webp",
        }
        for position in (2, 3)
    )
    # The whole answer: no email, maximum or leader has a place in it.
    assert lot == {
        "auction_id": auction.id,
        "lot_number": LOT,
        "title": "Leica M6 Classic",
        "status": "live",
        "photo": first,
        "price_cents": 100_00,
        "bid_count": 2,
        "is_watched": False,
        "description": "1986 body in black chrome.\nMeter tested.",
        "category": "Cameras",
        "location": "Minneapolis, MN",
        "photos": [first, second],
        "seller_id": seller.id,
        "seller_name": "Theo Lindqvist",
        "starting_price_cents": 80_00,
        # From $100 it is $5, and below that $1.
        "increment_cents": 5_00,
        "closed_at": None,
        "winner_bidder_number": None,
        "removed_by_admin": False,
        "viewer": None,
    }


async def test_a_scheduled_lot_has_its_start_and_starting_price(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    auction = await add_lot(db, seller, starts_in=timedelta(days=1))
    lot = await read(client)
    assert (lot["status"], lot["bid_count"]) == ("scheduled", 0)
    assert (lot["price_cents"], lot["starting_price_cents"]) == (80_00, 80_00)
    assert datetime.fromisoformat(lot["starts_at"]) == auction.starts_at


async def test_each_signed_in_person_reads_only_their_own_standing(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    auction = await add_lot(db, seller)
    leader, outbid, newcomer = [
        await add_user(db, name) for name in ("Lea Der", "Out Bid", "New Comer")
    ]
    start = (await read(client, await sign_in(db, newcomer)))["viewer"]
    assert (start["minimum_cents"], start["suggested_cents"]) == (80_00, 80_00)

    await bid(db, auction, outbid, 99_00)
    await bid(db, auction, leader, 150_00)
    nobody = {
        "is_seller": False,
        "standing": None,
        "bidder_number": None,
        "maximum_cents": None,
        "minimum_cents": 105_00,
        "suggested_cents": 105_00,
        "raise_may_add_cents": None,
        "order_id": None,
        "order_status": None,
    }
    expected = (
        (seller, nobody | {"is_seller": True}),
        (newcomer, nobody),
        (
            outbid,
            nobody | {"standing": "outbid", "bidder_number": 1, "maximum_cents": 99_00},
        ),
        (
            leader,
            nobody
            | {
                "standing": "leading",
                "bidder_number": 2,
                "maximum_cents": 150_00,
                "minimum_cents": 150_01,
                "suggested_cents": 155_00,
            },
        ),
    )
    shared = await read(client)
    for person, viewer in expected:
        lot = await read(client, await sign_in(db, person))
        assert lot["viewer"] == viewer, person.display_name
        # Everything else is what a visitor reads.
        assert {**lot, "viewer": None, "now": None} == {**shared, "now": None}


async def test_the_seller_of_a_deleted_account_is_not_named(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await add_lot(db, seller)
    await db.execute(
        update(User)
        .where(User.id == seller.id)
        .values(email=None, display_name=None, deleted_at=func.now())
    )
    await db.commit()
    lot = await read(client)
    assert (lot["seller_id"], lot["seller_name"]) == (None, "Deleted user")


async def test_an_unknown_lot_or_a_draft_is_not_found(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await add_lot(db, seller)
    draft = Listing(seller_id=seller.id, title="A draft")
    # Even one that somehow has a number already.
    numbered = Listing(seller_id=seller.id, title="A draft", lot_number=3001)
    db.add_all([draft, numbered])
    await db.commit()
    headers = await sign_in(db, seller)
    for number in (9999, draft.id, 3001, 2**63 - 1):
        for who in (None, headers):
            response = await client.get(f"/api/lots/{number}", headers=who)
            assert response.status_code == 404, number
            assert response.json() == {
                "code": "lot_not_found",
                "message": "There's no such lot.",
            }
    for number in ("0", "-1", "x", str(2**63)):
        assert (await client.get(f"/api/lots/{number}")).status_code == 422, number
