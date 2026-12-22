"""A leader whose maximum holds the price down is told a raise may move it, by at most one increment
at the current price, so the warning never reveals the runner-up's maximum (REQ-3, BUG-133)."""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.leader_raise import raise_may_add
from app.auctions.price import Maximum
from app.db.models import Auction
from tests.auctions.test_bidding import bidder_for
from tests.listings.test_lot_view import add_lot, bid, read
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio


@pytest.fixture
async def auction(db: AsyncSession) -> Auction:
    """Lot 2001, with a starting price of $80."""
    return await add_lot(db, await add_user(db, "Theo Lindqvist"))


async def test_a_leader_holding_the_price_down_is_told_the_price_may_rise_one_increment(
    client: AsyncClient, db: AsyncSession, auction: Auction
) -> None:
    rival = await add_user(db, "Rival Person")
    leader = await add_user(db, "Lea Der")
    await bid(db, auction, rival, 103_00)
    await bid(db, auction, leader, 104_00)
    lot = await read(client, await sign_in(db, leader))
    assert lot["price_cents"] == 104_00
    assert lot["viewer"]["standing"] == "leading"
    # One $5 increment at $104, never the exact $4, which would give away the rival's $103.
    assert lot["viewer"]["raise_may_add_cents"] == 5_00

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
    # Leader 2 at $104 holds the price at $104 against $103: one $5 increment at $104.
    assert raise_may_add([Maximum(1, 103_00), Maximum(2, 104_00)], 80_00, 2) == 5_00
    # Not the leader, or not holding the price down.
    assert raise_may_add([Maximum(1, 103_00), Maximum(2, 104_00)], 80_00, 1) is None
    assert raise_may_add([Maximum(1, 103_00), Maximum(2, 200_00)], 80_00, 2) is None
    assert raise_may_add([], 80_00, None) is None
    # The leader's maximum equals the rival's, and the earlier bid leads.
    assert raise_may_add([Maximum(1, 103_00), Maximum(2, 103_00)], 80_00, 1) == 5_00


@pytest.mark.parametrize("rival_maximum", [100_00, 101_00, 103_00])
async def test_the_amount_does_not_change_with_the_runner_ups_maximum(
    client: AsyncClient, db: AsyncSession, auction: Auction, rival_maximum: int
) -> None:
    # Each rival maximum leaves the leader's $104 holding the price at $104.
    await bid(db, auction, await add_user(db, "Rival Person"), rival_maximum)
    leader = await add_user(db, "Lea Der")
    await bid(db, auction, leader, 104_00)
    lot = await read(client, await sign_in(db, leader))
    assert lot["price_cents"] == 104_00
    assert lot["viewer"]["raise_may_add_cents"] == 5_00


def test_the_rule_gives_one_increment_whatever_the_runner_up_bid() -> None:
    # The mockup's lot 1302: the leader's $620 holds the price at $620, so as much as $10.
    for rival in (611_00, 615_00, 619_00):
        assert (
            raise_may_add([Maximum(1, rival), Maximum(2, 620_00)], 100_00, 2) == 10_00
        )
    # Batch QA's case: Garage's $650 against Priya's $645 or $641 reads $10 either way.
    for rival in (641_00, 645_00):
        assert (
            raise_may_add([Maximum(1, rival), Maximum(2, 650_00)], 100_00, 2) == 10_00
        )


@pytest.mark.parametrize("rival_maximum", [100_00, 101_00, 104_99])
async def test_whether_the_warning_shows_does_not_change_with_the_runner_ups_maximum(
    client: AsyncClient, db: AsyncSession, auction: Auction, rival_maximum: int
) -> None:
    # The leader's $105 is the price against each rival, even exactly $100, where a raise would
    # leave the price at $105. Warning only above $100 would give that $100 away (BUG-133 review).
    await bid(db, auction, await add_user(db, "Rival Person"), rival_maximum)
    leader = await add_user(db, "Lea Der")
    await bid(db, auction, leader, 105_00)
    lot = await read(client, await sign_in(db, leader))
    assert lot["price_cents"] == 105_00
    assert lot["viewer"]["standing"] == "leading"
    assert lot["viewer"]["raise_may_add_cents"] == 5_00


def test_the_rule_warns_every_leader_at_their_own_maximum() -> None:
    for rival in (100_00, 101_00, 104_99):
        assert raise_may_add([Maximum(1, rival), Maximum(2, 105_00)], 80_00, 2) == 5_00
    # Above their own maximum's price, or the only bidder: no warning.
    assert raise_may_add([Maximum(1, 100_00), Maximum(2, 106_00)], 80_00, 2) is None
    assert raise_may_add([Maximum(2, 105_00)], 80_00, 2) is None


async def test_a_leader_warned_against_a_rival_at_exactly_100_raises_without_moving_the_price(
    client: AsyncClient, db: AsyncSession, auction: Auction
) -> None:
    # STR-26's row: the leader's $105 against a rival at exactly $100 is warned, yet raising to $200
    # leaves the price at $105, since $100 plus its $5 increment is already $105.
    await bid(db, auction, await add_user(db, "Rival Person"), 100_00)
    leader = await add_user(db, "Lea Der")
    await bid(db, auction, leader, 105_00)
    assert (await read(client, await sign_in(db, leader)))["viewer"][
        "raise_may_add_cents"
    ] == 5_00

    response = await (await bidder_for(client, db, leader)).bid(auction.id, 200_00)
    assert response.status_code == 201, response.text
    assert response.json()["price_cents"] == 105_00
    after = await read(client, await sign_in(db, leader))
    assert after["price_cents"] == 105_00
    assert after["viewer"]["standing"] == "leading"
    assert after["viewer"]["raise_may_add_cents"] is None
