"""Verify a bid's closed auctions: sold and unsold lots, most recently closed first (REQ-25)."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, User
from tests.listings.test_browse import add_lot, now
from tests.support.accounts import add_user

pytestmark = pytest.mark.anyio

PATH = "/api/lots"
# What the Verify a bid page asks for.
VERIFY = (
    ("show", "closed"),
    ("sort", "recently_closed"),
    ("status", "sold"),
    ("status", "unsold"),
)


@pytest.fixture
async def seller(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lind")


async def closed(
    db: AsyncSession, seller: User, number: int, status: str, closed_at: datetime
) -> Auction:
    auction = await add_lot(db, seller, number, timedelta(days=-1), status=status)
    await db.execute(
        update(Auction).where(Auction.id == auction.id).values(closed_at=closed_at)
    )
    await db.commit()
    return auction


async def listed(
    client: AsyncClient, params: tuple[tuple[str, str], ...] = VERIFY, page: int = 1
) -> dict[str, Any]:
    response = await client.get(PATH, params=[*params, ("page", str(page))])
    assert response.status_code == 200, response.text
    found: dict[str, Any] = response.json()
    return found


def numbers(found: dict[str, Any]) -> list[int]:
    return [lot["lot_number"] for lot in found["lots"]]


async def test_sold_and_unsold_lots_come_newest_closed_first_each_with_its_close(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    start = await now(db)
    for number, status, hours in (
        (2001, "sold", 5),
        (2002, "unsold", 1),
        (2003, "cancelled", 0),
        (2004, "sold", 3),
        (2005, "unsold", 4),
    ):
        await closed(db, seller, number, status, start - timedelta(hours=hours))
    # Live and scheduled lots have not closed.
    await add_lot(db, seller, 2006)
    await add_lot(db, seller, 2007, status="scheduled")
    found = await listed(client)
    assert numbers(found) == [2002, 2004, 2005, 2001]
    assert found["total"] == 4
    for lot, hours in zip(found["lots"], (1, 3, 4, 5), strict=True):
        assert datetime.fromisoformat(lot["closed_at"]) == start - timedelta(
            hours=hours
        )
    assert {lot["status"] for lot in found["lots"]} == {"sold", "unsold"}


async def test_a_cancelled_auction_is_not_listed(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await closed(db, seller, 2001, "cancelled", await now(db))
    found = await listed(client)
    assert (found["lots"], found["total"]) == ([], 0)


async def test_one_status_alone_gives_only_its_lots(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    start = await now(db)
    await closed(db, seller, 2001, "sold", start)
    await closed(db, seller, 2002, "unsold", start)
    sold = (("show", "closed"), ("sort", "recently_closed"), ("status", "sold"))
    assert numbers(await listed(client, sold)) == [2001]


async def test_30_closed_auctions_give_24_then_6(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    start = await now(db)
    # The later the number, the more recently it closed.
    for number in range(2001, 2031):
        status = "sold" if number % 2 else "unsold"
        await closed(
            db, seller, number, status, start - timedelta(minutes=3000 - number)
        )
    first, second = await listed(client), await listed(client, page=2)
    assert numbers(first) == list(range(2030, 2006, -1))
    assert numbers(second) == list(range(2006, 2000, -1))
    for found in (first, second):
        assert (found["total"], found["pages"]) == (30, 2)


async def test_auctions_closed_at_the_same_moment_keep_one_order(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    moment = await now(db)
    ids = [
        (await closed(db, seller, number, "sold", moment)).id
        for number in (2003, 2001, 2002)
    ]
    by_auction = [2003, 2001, 2002]
    assert ids == sorted(ids)
    for _ in range(3):
        assert numbers(await listed(client)) == by_auction


async def test_the_sort_and_the_status_are_refused_outside_the_closed_view(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await closed(db, seller, 2001, "sold", await now(db))
    for params in (
        [("sort", "recently_closed")],
        [("show", "live"), ("sort", "recently_closed")],
        [("show", "scheduled"), ("sort", "recently_closed")],
        [("status", "sold")],
        [("show", "ending_soon"), ("status", "sold"), ("status", "unsold")],
        [("show", "closed"), ("status", "live")],
        [("show", "closed"), ("status", "cancelled")],
    ):
        response = await client.get(PATH, params=params)
        assert response.status_code == 422, params
        assert response.json()["code"] == "invalid_fields", params


async def test_the_closed_view_still_holds_cancelled_lots_without_a_status(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    start = await now(db)
    await closed(db, seller, 2001, "cancelled", start)
    await closed(db, seller, 2002, "sold", start - timedelta(hours=1))
    found = await listed(client, (("show", "closed"), ("sort", "recently_closed")))
    assert numbers(found) == [2001, 2002]
