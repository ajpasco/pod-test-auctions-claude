"""The browse page's banner: the three live auctions with the most bids (REQ-6 AC7)."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, User
from app.seed import sample
from tests.listings.test_browse import now
from tests.listings.test_filters import lot
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

PATH = "/api/featured"


@pytest.fixture
async def seller(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lind")


async def featured(
    client: AsyncClient, headers: dict[str, str] | None = None
) -> dict[str, Any]:
    response = await client.get(PATH, headers=headers)
    assert response.status_code == 200, response.text
    found: dict[str, Any] = response.json()
    return found


def numbers(found: dict[str, Any]) -> list[int]:
    return [lot["lot_number"] for lot in found["lots"]]


async def test_the_sample_lots_with_the_most_bids_come_first(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The photos need a server of their own, and this test looks at none.
    monkeypatch.setattr("app.seed.listings._store_photos", lambda settings: None)
    await sample.main()
    found = await featured(client)
    # 47, 31 and 26 bids.
    assert numbers(found) == [1308, 1304, 1291]
    porsche = found["lots"][0]
    assert porsche["title"] == "1989 Porsche 911 Turbo"
    assert porsche["price_cents"] == 128_500_00
    assert porsche["bid_count"] == 47
    assert porsche["status"] == "live"
    assert porsche["photo"]["medium_url"]
    assert porsche["is_watched"] is False


async def test_two_live_lots_one_and_none(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    assert numbers(await featured(client)) == []
    first = await lot(db, seller, 2001, bids=4)
    assert numbers(await featured(client)) == [2001]
    await lot(db, seller, 2002, bids=9)
    assert numbers(await featured(client)) == [2002, 2001]
    await db.execute(
        update(Auction).where(Auction.id == first.id).values(status="cancelled")
    )
    await db.commit()
    assert numbers(await featured(client)) == [2002]


async def test_lots_with_equal_bids_keep_one_order(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    # The first added leads a tie, whatever its number.
    for number, bids in ((2003, 5), (2001, 5), (2002, 5), (2004, 5)):
        await lot(db, seller, number, bids=bids)
    for _ in range(5):
        assert numbers(await featured(client)) == [2003, 2001, 2002]


async def test_only_live_lots_that_have_not_ended_are_featured(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await lot(db, seller, 2001, bids=1)
    await lot(db, seller, 2002, bids=90, status="scheduled")
    await lot(db, seller, 2003, bids=90, status="sold")
    await lot(db, seller, 2004, bids=90, status="unsold")
    await lot(db, seller, 2005, bids=90, status="cancelled")
    # Past its end, even before the worker has closed it.
    await lot(db, seller, 2006, bids=90, ends_in=timedelta(seconds=-1))
    assert numbers(await featured(client)) == [2001]


async def test_anyone_sees_the_same_lots_and_the_databases_time(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await lot(db, seller, 2001, bids=3)
    before = await now(db)
    visitor = await featured(client)
    told = datetime.fromisoformat(visitor["now"])
    # The answer holds whole milliseconds.
    assert before - timedelta(milliseconds=1) <= told <= await now(db)

    priya = await add_user(db, "Priya Raman")
    signed_in = await featured(client, await sign_in(db, priya))
    assert numbers(signed_in) == numbers(visitor) == [2001]
