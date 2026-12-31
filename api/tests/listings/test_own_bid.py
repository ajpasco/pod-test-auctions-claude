"""A bidder's own bid on the lot they bid on, and no one else's (REQ-3 AC8 to AC12, REQ-14 AC4,
the privacy table)."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import bidding
from app.auctions.price import Maximum
from app.db.models import Auction, User
from app.listings import lot_view
from tests.auctions.test_bidding import bidder_for
from tests.listings.test_lot_view import add_lot, bid, read
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

HIGHEST = 1_000_000_00


@pytest.fixture
async def seller(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


@pytest.fixture
async def auction(db: AsyncSession, seller: User) -> Auction:
    """Lot 2001, with a starting price of $80."""
    return await add_lot(db, seller)


async def viewer_of(
    client: AsyncClient, db: AsyncSession, user: User
) -> dict[str, Any]:
    viewer: dict[str, Any] = (await read(client, await sign_in(db, user)))["viewer"]
    return viewer


async def test_a_confirmed_bid_shows_on_the_lot_as_leading_with_its_maximum(
    client: AsyncClient, db: AsyncSession, auction: Auction
) -> None:
    await bid(db, auction, await add_user(db, "Rival Person"), 99_00)
    priya = await add_user(db, "Priya Raman")
    before = await viewer_of(client, db, priya)
    # The field starts one increment above the price of $80.
    assert (before["minimum_cents"], before["suggested_cents"]) == (81_00, 81_00)

    response = await (await bidder_for(client, db, priya)).bid(auction.id, 131_00)
    assert response.status_code == 201, response.text
    receipt = response.json()
    assert (receipt["bid_number"], receipt["is_leading"]) == (2, True)
    assert (receipt["price_cents"], receipt["maximum_cents"]) == (100_00, 131_00)

    lot = await read(client, await sign_in(db, priya))
    assert (lot["bid_count"], lot["price_cents"]) == (2, 100_00)
    assert lot["viewer"] | {"bidder_number": None} == {
        "is_seller": False,
        "standing": "leading",
        "bidder_number": None,
        "maximum_cents": 131_00,
        # Above their own maximum, and the field starts one increment above it.
        "minimum_cents": 131_01,
        "suggested_cents": 136_00,
        "raise_may_add_cents": None,
        "order_id": None,
        "order_status": None,
    }


async def test_a_bid_below_the_leaders_maximum_shows_as_outbid_with_its_maximum(
    client: AsyncClient, db: AsyncSession, auction: Auction
) -> None:
    await bid(db, auction, await add_user(db, "Lea Der"), 129_00)
    priya = await add_user(db, "Priya Raman")
    response = await (await bidder_for(client, db, priya)).bid(auction.id, 120_00)
    assert response.status_code == 201, response.text
    assert (response.json()["is_leading"], response.json()["price_cents"]) == (
        False,
        125_00,
    )

    viewer = await viewer_of(client, db, priya)
    assert (viewer["standing"], viewer["maximum_cents"]) == ("outbid", 120_00)
    assert (viewer["minimum_cents"], viewer["suggested_cents"]) == (130_00, 130_00)


async def test_no_one_else_reads_this_bidders_maximum(
    client: AsyncClient, db: AsyncSession, seller: User, auction: Auction
) -> None:
    priya = await add_user(db, "Priya Raman")
    rival = await add_user(db, "Rival Person")
    # An amount that appears nowhere else.
    secret = 987_654_32
    await bid(db, auction, priya, secret)
    await bid(db, auction, rival, 150_00)

    own = await client.get("/api/lots/2001", headers=await sign_in(db, priya))
    assert own.json()["viewer"]["maximum_cents"] == secret
    for who in (rival, seller, None):
        headers = await sign_in(db, who) if who else None
        answer = await client.get("/api/lots/2001", headers=headers)
        assert answer.status_code == 200
        for shown in (str(secret), "987654", "987,654", "9876543"):
            assert shown not in answer.text, who and who.display_name
        viewer = answer.json()["viewer"]
        if viewer:
            assert viewer["maximum_cents"] in (None, 150_00)


async def test_the_last_two_messages_have_what_they_need(
    client: AsyncClient, db: AsyncSession, auction: Auction
) -> None:
    """A price of $999,900, and a leader whose maximum is $1,000,000."""
    rival = await add_user(db, "Rival Person")
    leader = await add_user(db, "Lea Der")
    await bid(db, auction, rival, 999_400_00)
    await bid(db, auction, leader, HIGHEST)
    lot = await read(client)
    assert lot["price_cents"] == 999_900_00

    for person, standing, maximum in (
        (rival, "outbid", 999_400_00),
        (leader, "leading", HIGHEST),
        (await add_user(db, "New Comer"), None, None),
    ):
        viewer = await viewer_of(client, db, person)
        assert (viewer["standing"], viewer["maximum_cents"]) == (standing, maximum)
        # No amount may be entered, so the form gives way to the message.
        assert viewer["minimum_cents"] > HIGHEST, person.display_name


async def test_a_first_bid_saved_during_the_read_is_never_outbid_without_a_maximum(
    client: AsyncClient,
    db: AsyncSession,
    auction: Auction,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """BUG-92: the bidder and the auction are read as of one moment."""
    await bid(db, auction, await add_user(db, "Lea Der"), 200_00)
    priya = await add_user(db, "Priya Raman")
    headers = await sign_in(db, priya)
    reads = bidding.highest_maximums

    async def bid_meanwhile(
        session: AsyncSession, auction_id: int, last_sequence: int
    ) -> list[Maximum]:
        # Priya's first bid is saved after the lot was read and before its bids are.
        await bid(db, auction, priya, 150_00)
        return await reads(session, auction_id, last_sequence)

    monkeypatch.setattr(lot_view, "highest_maximums", bid_meanwhile)
    viewer = (await read(client, headers))["viewer"]
    monkeypatch.setattr(lot_view, "highest_maximums", reads)

    # As before the bid, or as after it, but never a mix of the two.
    assert viewer["standing"] in (None, "outbid")
    if viewer["standing"] is None:
        assert (viewer["bidder_number"], viewer["maximum_cents"]) == (None, None)
    else:
        assert viewer["maximum_cents"] == 150_00
    after = await viewer_of(client, db, priya)
    assert (after["standing"], after["maximum_cents"]) == ("outbid", 150_00)
