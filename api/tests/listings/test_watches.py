"""Watching lots, and the watchlist (REQ-7 AC1, AC6)."""

import os
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import csrf
from app.db.models import Auction, User, Watch
from tests.listings.test_browse import add_lot
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

ORIGIN = f"http://{os.environ['APP_HOST']}"


@pytest.fixture
async def seller(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lind")


async def signed_in(db: AsyncSession, name: str) -> dict[str, str]:
    """The headers a new account's browser sends with a change."""
    session = await sign_in(db, await add_user(db, name))
    token = csrf.token_for(session["Cookie"].partition("=")[2])
    return {**session, "Origin": ORIGIN, "X-CSRF-Token": token}


async def watch(client: AsyncClient, headers: dict[str, str], auction: int) -> None:
    response = await client.put(f"/api/auctions/{auction}/watch", headers=headers)
    assert response.status_code == 204, response.text


async def unwatch(client: AsyncClient, headers: dict[str, str], auction: int) -> None:
    response = await client.delete(f"/api/auctions/{auction}/watch", headers=headers)
    assert response.status_code == 204, response.text


async def watchlist(
    client: AsyncClient, headers: dict[str, str]
) -> list[dict[str, Any]]:
    response = await client.get("/api/watches", headers=headers)
    assert response.status_code == 200, response.text
    lots: list[dict[str, Any]] = response.json()["lots"]
    return lots


def numbers(lots: list[dict[str, Any]]) -> list[int]:
    return [lot["lot_number"] for lot in lots]


async def hearts(
    client: AsyncClient, headers: dict[str, str] | None
) -> dict[str, dict[int, bool]]:
    """Whether each lot shows as watched, on the cards, in the banner and on the lot."""
    found = (await client.get("/api/lots", headers=headers)).json()["lots"]
    featured = (await client.get("/api/featured", headers=headers)).json()["lots"]
    lots = {}
    for card in found:
        response = await client.get(f"/api/lots/{card['lot_number']}", headers=headers)
        lots[card["lot_number"]] = response.json()["is_watched"]
    return {
        "cards": {card["lot_number"]: card["is_watched"] for card in found},
        "banner": {card["lot_number"]: card["is_watched"] for card in featured},
        "lot": lots,
    }


async def watches(db: AsyncSession) -> int:
    return await db.scalar(select(func.count()).select_from(Watch)) or 0


async def test_a_watched_lot_is_in_the_watchlist_and_watched_everywhere(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    hasselblad = await add_lot(db, seller, 1270, title="Hasselblad 500C/M")
    await add_lot(db, seller, 1268)
    pia = await signed_in(db, "Pia Rossi")
    assert await watchlist(client, pia) == []

    await watch(client, pia, hasselblad.id)
    lots = await watchlist(client, pia)
    assert numbers(lots) == [1270]
    assert lots[0]["title"] == "Hasselblad 500C/M"
    assert lots[0]["status"] == "live"
    assert lots[0]["is_watched"] is True
    assert lots[0]["photo"]["medium_url"]
    shown = await hearts(client, pia)
    assert shown == {
        "cards": {1268: False, 1270: True},
        "banner": {1268: False, 1270: True},
        "lot": {1268: False, 1270: True},
    }


async def test_unwatching_takes_it_off_the_list(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    first = await add_lot(db, seller, 1270)
    second = await add_lot(db, seller, 1268)
    pia = await signed_in(db, "Pia Rossi")
    await watch(client, pia, first.id)
    await watch(client, pia, second.id)
    await unwatch(client, pia, first.id)
    assert numbers(await watchlist(client, pia)) == [1268]
    assert (await hearts(client, pia))["lot"] == {1268: True, 1270: False}


async def test_asking_twice_is_the_same_as_once(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    lot = await add_lot(db, seller, 1270)
    pia = await signed_in(db, "Pia Rossi")
    await watch(client, pia, lot.id)
    await watch(client, pia, lot.id)
    assert numbers(await watchlist(client, pia)) == [1270]
    await unwatch(client, pia, lot.id)
    await unwatch(client, pia, lot.id)
    assert await watchlist(client, pia) == []


async def test_quick_selections_end_as_the_last_one(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    lot = await add_lot(db, seller, 1270)
    pia = await signed_in(db, "Pia Rossi")
    await watch(client, pia, lot.id)
    await unwatch(client, pia, lot.id)
    await watch(client, pia, lot.id)
    assert numbers(await watchlist(client, pia)) == [1270]
    await unwatch(client, pia, lot.id)
    assert await watchlist(client, pia) == []


async def test_a_visitor_is_asked_to_sign_in_and_nothing_is_saved(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    lot = await add_lot(db, seller, 1270)
    visitor = {"Origin": ORIGIN}
    for response in (
        await client.put(f"/api/auctions/{lot.id}/watch", headers=visitor),
        await client.delete(f"/api/auctions/{lot.id}/watch", headers=visitor),
        await client.get("/api/watches"),
    ):
        assert response.status_code == 401, response.text
        assert response.json()["code"] == "not_signed_in"
    assert await watches(db) == 0
    assert (await hearts(client, None))["cards"] == {1270: False}


async def test_a_change_without_the_csrf_token_is_refused(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    lot = await add_lot(db, seller, 1270)
    pia = await signed_in(db, "Pia Rossi")
    for changed in ({"X-CSRF-Token": "made-up"}, {"Origin": "https://evil.example"}):
        response = await client.put(
            f"/api/auctions/{lot.id}/watch", headers={**pia, **changed}
        )
        assert response.status_code == 403, response.text
    assert await watches(db) == 0


async def test_another_account_cannot_read_or_change_this_watchlist(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    lot = await add_lot(db, seller, 1270)
    pia = await signed_in(db, "Pia Rossi")
    sam = await signed_in(db, "Sam Ortiz")
    await watch(client, pia, lot.id)

    # Sam sees only his own: none, and no heart on Pia's lot.
    assert await watchlist(client, sam) == []
    assert (await hearts(client, sam))["lot"] == {1270: False}
    # His unwatch changes only his own, so Pia still watches it.
    await unwatch(client, sam, lot.id)
    assert numbers(await watchlist(client, pia)) == [1270]
    # His watch is his own, and leaves hers as it was when he stops.
    await watch(client, sam, lot.id)
    await unwatch(client, pia, lot.id)
    assert numbers(await watchlist(client, sam)) == [1270]
    assert await watchlist(client, pia) == []


async def test_watching_a_lot_that_does_not_exist_is_refused(
    client: AsyncClient, db: AsyncSession
) -> None:
    pia = await signed_in(db, "Pia Rossi")
    response = await client.put("/api/auctions/999999/watch", headers=pia)
    assert response.status_code == 404, response.text
    assert response.json()["code"] == "lot_not_found"
    assert await watches(db) == 0


@pytest.mark.parametrize("status", ["sold", "unsold", "cancelled"])
async def test_a_watched_lot_that_closed_stays_with_its_status(
    client: AsyncClient, db: AsyncSession, seller: User, status: str
) -> None:
    lot = await add_lot(db, seller, 1270)
    pia = await signed_in(db, "Pia Rossi")
    await watch(client, pia, lot.id)
    await db.execute(update(Auction).where(Auction.id == lot.id).values(status=status))
    await db.commit()
    lots = await watchlist(client, pia)
    assert numbers(lots) == [1270]
    assert lots[0]["status"] == status
    # And can still be unwatched.
    await unwatch(client, pia, lot.id)
    assert await watchlist(client, pia) == []


async def test_the_watchlist_shows_open_lots_first_ending_soonest(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    later = await add_lot(db, seller, 1301, ends_in=timedelta(days=2))
    sooner = await add_lot(db, seller, 1302, ends_in=timedelta(hours=1))
    closed = await add_lot(db, seller, 1303, ends_in=timedelta(hours=-1), status="sold")
    pia = await signed_in(db, "Pia Rossi")
    for each in (closed, later, sooner):
        await watch(client, pia, each.id)
    assert numbers(await watchlist(client, pia)) == [1302, 1301, 1303]


# STR-63: 24 a page (REQ-21 AC2), and every lot without `page` for one release (REQ-21 AC3).


async def watched_page(
    client: AsyncClient, headers: dict[str, str], page: int
) -> dict[str, Any]:
    response = await client.get("/api/watches", headers=headers, params={"page": page})
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


async def thirty_watched(
    client: AsyncClient, db: AsyncSession, seller: User, headers: dict[str, str]
) -> None:
    for number in range(1, 31):
        lot = await add_lot(db, seller, 4000 + number, ends_in=timedelta(hours=number))
        await watch(client, headers, lot.id)


async def test_30_watched_lots_make_24_on_the_first_page_and_6_on_the_next(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    pia = await signed_in(db, "Pia Rossi")
    await thirty_watched(client, db, seller, pia)
    first = await watched_page(client, pia, 1)
    second = await watched_page(client, pia, 2)
    assert (first["page"], first["pages"], first["total"]) == (1, 2, 30)
    assert (second["page"], second["pages"], second["total"]) == (2, 2, 30)
    assert numbers(first["lots"]) == [4000 + n for n in range(1, 25)]
    assert numbers(second["lots"]) == [4000 + n for n in range(25, 31)]
    assert first["now"] and second["now"]


async def test_without_a_page_the_watchlist_still_has_every_lot(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    pia = await signed_in(db, "Pia Rossi")
    await thirty_watched(client, db, seller, pia)
    assert numbers(await watchlist(client, pia)) == [4000 + n for n in range(1, 31)]


async def test_a_page_past_the_last_is_empty_with_the_right_total(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    pia = await signed_in(db, "Pia Rossi")
    await thirty_watched(client, db, seller, pia)
    past = await watched_page(client, pia, 3)
    assert (past["lots"], past["page"], past["pages"], past["total"]) == ([], 3, 2, 30)


async def test_a_page_counts_only_the_lots_this_account_watches(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    pia = await signed_in(db, "Pia Rossi")
    sam = await signed_in(db, "Sam Ortiz")
    await thirty_watched(client, db, seller, pia)
    await watch(client, sam, (await add_lot(db, seller, 4100)).id)
    mine = await watched_page(client, sam, 1)
    assert (numbers(mine["lots"]), mine["total"], mine["pages"]) == ([4100], 1, 1)
