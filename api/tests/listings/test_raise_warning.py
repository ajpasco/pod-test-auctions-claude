"""A leader whose maximum holds the price down is told how far a raise may move it (REQ-3)."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.price import Maximum
from app.db.models import Auction
from app.listings.lot_view import raise_may_add
from tests.auctions.test_bidding import bidder_for
from tests.listings.test_lot_view import add_lot, bid, read
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio


@pytest.fixture
async def auction(db: AsyncSession) -> Auction:
    """Lot 2001, with a starting price of $80."""
    return await add_lot(db, await add_user(db, "Theo Lindqvist"))


async def test_a_leader_holding_the_price_down_is_told_by_how_much_it_may_rise(
    client: AsyncClient, db: AsyncSession, auction: Auction
) -> None:
    rival = await add_user(db, "Rival Person")
    leader = await add_user(db, "Lea Der")
    await bid(db, auction, rival, 103_00)
    await bid(db, auction, leader, 104_00)
    lot = await read(client, await sign_in(db, leader))
    assert lot["price_cents"] == 104_00
    assert lot["viewer"]["standing"] == "leading"
    # The rival's $103 and one $5 increment would make $108.
    assert lot["viewer"]["raise_may_add_cents"] == 4_00

    response = await (await bidder_for(client, db, leader)).bid(auction.id, 200_00)
    assert response.status_code == 201, response.text
    assert response.json()["price_cents"] == 108_00
    after = await read(client, await sign_in(db, leader))
    assert after["price_cents"] == 108_00
    assert after["viewer"]["raise_may_add_cents"] is None


async def test_a_leader_whose_maximum_is_not_holding_the_price_is_not_warned(
    client: AsyncClient, db: AsyncSession, auction: Auction
) -> None:
    rival = await add_user(db, "Rival Person")
    leader = await add_user(db, "Lea Der")
    await bid(db, auction, rival, 103_00)
    await bid(db, auction, leader, 200_00)
    lot = await read(client, await sign_in(db, leader))
    assert lot["price_cents"] == 108_00
    assert lot["viewer"]["raise_may_add_cents"] is None


async def test_no_one_but_the_leader_is_warned(
    client: AsyncClient, db: AsyncSession, auction: Auction
) -> None:
    rival = await add_user(db, "Rival Person")
    leader = await add_user(db, "Lea Der")
    await bid(db, auction, rival, 103_00)
    await bid(db, auction, leader, 104_00)
    for who in (rival, await add_user(db, "New Comer")):
        viewer = (await read(client, await sign_in(db, who)))["viewer"]
        assert viewer["raise_may_add_cents"] is None, who.display_name


async def test_a_lone_leader_is_not_warned(
    client: AsyncClient, db: AsyncSession, auction: Auction
) -> None:
    leader = await add_user(db, "Lea Der")
    # Their maximum is the starting price itself, and still no one is against it.
    await bid(db, auction, leader, 80_00)
    viewer = (await read(client, await sign_in(db, leader)))["viewer"]
    assert viewer["standing"] == "leading"
    assert viewer["raise_may_add_cents"] is None


def test_the_rule_on_its_own() -> None:
    # Leader 2 at $104 holds the price at $104 against $103: a raise may add $4.
    assert raise_may_add([Maximum(1, 103_00), Maximum(2, 104_00)], 80_00, 2) == 4_00
    # Not the leader, or not holding the price down.
    assert raise_may_add([Maximum(1, 103_00), Maximum(2, 104_00)], 80_00, 1) is None
    assert raise_may_add([Maximum(1, 103_00), Maximum(2, 200_00)], 80_00, 2) is None
    assert raise_may_add([], 80_00, None) is None
    # The leader's maximum equals the rival's, and the earlier bid leads.
    assert raise_may_add([Maximum(1, 103_00), Maximum(2, 103_00)], 80_00, 1) == 5_00
