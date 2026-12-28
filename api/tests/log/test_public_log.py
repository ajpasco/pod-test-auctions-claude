"""The public bid log of an auction, and the file **Save log** downloads (REQ-10 AC1, AC2, AC3, AC5,
AC6 and AC13, the privacy table). The verifier reads that file, so its shape is pinned here."""

import json
from datetime import timedelta
from typing import Any
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import bidding
from app.auctions.clock import in_ms
from app.db.models import Auction, Listing, User
from app.listings import drafts
from app.log import entries
from app.log.fingerprints import FIRST_PREVIOUS, body, fingerprint, receipt_code
from tests.support.accounts import add_user

pytestmark = pytest.mark.anyio

LOT = 3001
NAMES = ("Priya Raman", "Marcus Webb", "Ines Duarte", "Kofi Mensah")

# The pinned shape of the saved file and of each entry in it. The verifier depends on these names.
FILE_FIELDS = {
    "lot",
    "title",
    "status",
    "saved_at",
    "start",
    "winner",
    "price",
    "public_copy_url",
    "entries",
}
ENTRY_FIELDS = {"seq", "kind", "data", "previous", "hash"}
# The file's entries also name their lot, and a bid carries its receipt code (REQ-19, REQ-20).
SAVED_ENTRY_FIELDS = ENTRY_FIELDS | {"lot", "code"}
OPENED_FIELDS = {"start", "starts", "ends", "seller"}
BID_FIELDS = {"bid", "bidder", "time", "seal"}


@pytest.fixture
async def seller(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lindqvist")


@pytest.fixture
async def bidders(db: AsyncSession) -> list[User]:
    return [await add_user(db, name) for name in NAMES]


async def add_lot(
    db: AsyncSession, seller: User, starts_in: timedelta | None = None
) -> Auction:
    """Lot 3001, live at once with a starting price of $80, or scheduled."""
    now = await db.scalar(select(func.clock_timestamp()))
    assert now
    listing = Listing(
        seller_id=seller.id,
        title="Leica M6 Classic",
        description="1986 body in black chrome.",
        category="Cameras",
        location="Minneapolis, MN",
        starting_price_cents=80_00,
        length_days=3,
        starts_at=now + starts_in if starts_in else None,
    )
    db.add(listing)
    await db.flush()
    await drafts.publish(db, listing, {"ready"}, LOT)
    auction = (
        await db.scalars(select(Auction).where(Auction.listing_id == listing.id))
    ).one()
    await db.commit()
    return auction


async def bid(db: AsyncSession, auction_id: int, users: list[User], count: int) -> None:
    """`count` bids, each $100 above the last, from each bidder in turn."""
    for place in range(count):
        user = users[place % len(users)]
        await bidding.place(db, auction_id, user.id, (place + 1) * 100_00, uuid4())
        await db.commit()


async def cancel(db: AsyncSession, auction_id: int) -> None:
    """What an admin's removal does to the auction (STR-48): its row locked, its status set and the
    cancelled entry added, in one transaction."""
    auction = await db.scalar(
        select(Auction).where(Auction.id == auction_id).with_for_update()
    )
    assert auction
    auction.status = "cancelled"
    now = await db.scalar(select(func.clock_timestamp()))
    assert now
    await entries.add(
        db,
        auction_id,
        "cancelled",
        {"time": in_ms(now), "reason": "The maker could not be confirmed."},
    )
    await db.commit()


async def read_log(
    client: AsyncClient, auction_id: int, before: int | None = None
) -> dict[str, Any]:
    query = "" if before is None else f"?before={before}"
    response = await client.get(f"/api/auctions/{auction_id}/log{query}")
    assert response.status_code == 200, response.text
    page: dict[str, Any] = response.json()
    return page


async def read_whole_log(client: AsyncClient, auction_id: int) -> list[dict[str, Any]]:
    """Every entry, newest first, as **Show earlier bids** gives them to the end."""
    page = await read_log(client, auction_id)
    found = list(page["entries"])
    while page["earlier_than"] is not None:
        page = await read_log(client, auction_id, page["earlier_than"])
        found += page["entries"]
    return found


async def save_log(client: AsyncClient, auction_id: int) -> dict[str, Any]:
    response = await client.get(f"/api/auctions/{auction_id}/log/file")
    assert response.status_code == 200, response.text
    saved: dict[str, Any] = json.loads(response.text)
    return saved


def keys(value: object) -> set[str]:
    """Every key at any depth."""
    match value:
        case dict():
            return set(value).union(*map(keys, value.values()))
        case list():
            return set().union(*map(keys, value))
        case _:
            return set()


def assert_chain(oldest_first: list[dict[str, Any]]) -> None:
    """Each entry's fingerprint recomputes, with lot 3001 in its body, and names the one before
    it."""
    previous = FIRST_PREVIOUS
    for seq, entry in enumerate(oldest_first, start=1):
        assert entry["seq"] == seq
        assert entry["previous"] == previous
        assert entry["hash"] == fingerprint(
            previous, body(lot=LOT, seq=seq, kind=entry["kind"], data=entry["data"])
        )
        previous = entry["hash"]


async def test_a_visitor_reads_the_log_newest_first_with_every_maximum_sealed(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 47)

    page = await read_log(client, auction.id)

    assert {key: page[key] for key in page if key != "entries"} == {
        "auction_id": auction.id,
        "lot_number": LOT,
        "title": "Leica M6 Classic",
        "status": "live",
        "bid_count": 47,
        "earlier_than": page["entries"][-1]["seq"],
    }
    first = page["entries"][0]
    assert first["kind"] == "bid"
    assert first["data"]["bid"] == 47
    # Bid 47 is the 48th entry, after the opened one.
    assert first["seq"] == 48
    seqs = [entry["seq"] for entry in page["entries"]]
    assert seqs == sorted(seqs, reverse=True)
    for entry in page["entries"]:
        assert set(entry) == ENTRY_FIELDS
        assert set(entry["data"]) == BID_FIELDS
        assert len(entry["data"]["seal"]) == 64
    assert {"maximum", "salt"}.isdisjoint(keys(page))


async def test_show_earlier_bids_gives_every_bid_once_then_the_opened_entry(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 47)

    found = await read_whole_log(client, auction.id)

    assert [entry["seq"] for entry in found] == list(range(48, 0, -1))
    assert [entry["data"]["bid"] for entry in found[:-1]] == list(range(47, 0, -1))
    assert found[-1]["kind"] == "opened"
    assert set(found[-1]["data"]) == OPENED_FIELDS
    assert_chain(found[::-1])


async def test_the_saved_log_of_a_live_lot_is_pinned_json_with_no_maximum_or_salt(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 5)

    response = await client.get(f"/api/auctions/{auction.id}/log/file")
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("application/json")
    saved = json.loads(response.text)

    assert set(saved) == FILE_FIELDS
    assert saved["lot"] == LOT
    assert saved["title"] == "Leica M6 Classic"
    assert saved["status"] == "live"
    assert saved["start"] == 80_00
    assert saved["winner"] is None
    # The price the lot shows while live (REQ-20 AC2).
    await db.refresh(auction)
    assert saved["price"] == auction.current_price_cents
    assert saved["public_copy_url"] is None
    assert saved["saved_at"]
    # Oldest first, so the verifier reads it in order.
    assert [entry["kind"] for entry in saved["entries"]] == ["opened"] + ["bid"] * 5
    for entry in saved["entries"]:
        assert set(entry) == SAVED_ENTRY_FIELDS
        assert entry["lot"] == LOT
    assert set(saved["entries"][0]["data"]) == OPENED_FIELDS
    assert saved["entries"][0]["code"] is None
    for number, entry in enumerate(saved["entries"][1:], start=1):
        assert set(entry["data"]) == BID_FIELDS
        assert entry["data"]["bid"] == number
        assert entry["code"] == receipt_code(number, entry["hash"])
    assert_chain(saved["entries"])
    assert {"maximum", "maximum_cents", "salt"}.isdisjoint(keys(saved))
    # No maximum in any form: $100 to $500.
    for place in range(1, 6):
        assert str(place * 100_00) not in response.text


async def test_neither_the_log_nor_the_file_names_anybody(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 8)

    page = await client.get(f"/api/auctions/{auction.id}/log")
    saved = await client.get(f"/api/auctions/{auction.id}/log/file")

    for response in (page, saved):
        assert response.status_code == 200, response.text
        for person in (seller, *bidders):
            assert person.display_name
            assert person.display_name not in response.text
            assert person.email not in response.text
        fields = keys(response.json())
        assert {"user_id", "account", "account_id", "email", "name"}.isdisjoint(fields)
        assert {"seller_id", "seller_name", "display_name"}.isdisjoint(fields)
    # Bidders are numbers in the auction, from 1; the seller is 0.
    numbers = {entry["data"]["bidder"] for entry in page.json()["entries"]}
    assert numbers == {1, 2, 3, 4}


async def test_a_lot_with_no_bids_has_only_its_opened_entry(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    auction = await add_lot(db, seller)

    page = await read_log(client, auction.id)
    saved = await save_log(client, auction.id)

    assert page["bid_count"] == 0
    assert page["earlier_than"] is None
    assert [entry["kind"] for entry in page["entries"]] == ["opened"]
    assert [entry["kind"] for entry in saved["entries"]] == ["opened"]
    assert page["entries"][0]["data"]["start"] == 80_00
    assert page["entries"][0]["data"]["seller"] == 0


async def test_a_cancelled_lot_ends_with_its_cancelled_entry_and_stays_sealed(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 6)
    await cancel(db, auction.id)

    page = await read_log(client, auction.id)
    found = await read_whole_log(client, auction.id)
    saved = await save_log(client, auction.id)

    assert page["status"] == "cancelled"
    assert page["entries"][0]["kind"] == "cancelled"
    assert page["entries"][0]["data"]["reason"] == "The maker could not be confirmed."
    assert [entry["kind"] for entry in found] == ["cancelled"] + ["bid"] * 6 + [
        "opened"
    ]
    assert saved["status"] == "cancelled"
    assert saved["entries"][-1]["kind"] == "cancelled"
    assert saved["winner"] is None
    assert saved["price"] is None
    assert_chain(saved["entries"])
    for log in (page, saved):
        assert "revealed" not in {entry["kind"] for entry in log["entries"]}
        assert {"maximum", "maximum_cents", "salt"}.isdisjoint(keys(log))


async def test_the_log_of_an_unknown_auction_or_a_draft_is_not_found(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    auction = await add_lot(db, seller)
    draft = Listing(seller_id=seller.id, title="Draft only")
    db.add(draft)
    await db.commit()

    for missing in (auction.id + 1000, draft.id + 1000, draft.id):
        if missing == auction.id:
            continue
        for path in ("", "/file"):
            response = await client.get(f"/api/auctions/{missing}/log{path}")
            assert response.status_code == 404, response.text
            assert response.json()["code"] == "log_not_found"
            assert response.json()["message"] == "There's no such lot."


async def test_a_scheduled_lot_has_an_empty_log(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    auction = await add_lot(db, seller, starts_in=timedelta(days=1))

    page = await read_log(client, auction.id)
    saved = await save_log(client, auction.id)

    assert page["status"] == "scheduled"
    assert page["entries"] == []
    assert page["earlier_than"] is None
    assert saved["entries"] == []


# The lot's bid history (STR-65, REQ-24): the log with `only=bids`. Its imports are here, so the
# lines above stay as STR-28 wrote them.

from app.auctions import closing
from app.auctions.clock import db_now


async def read_bids(
    client: AsyncClient, auction_id: int, before: int | None = None
) -> dict[str, Any]:
    query = "?only=bids" if before is None else f"?only=bids&before={before}"
    response = await client.get(f"/api/auctions/{auction_id}/log{query}")
    assert response.status_code == 200, response.text
    page: dict[str, Any] = response.json()
    return page


async def close_now(db: AsyncSession, auction_id: int) -> None:
    """Moves the end into the past and closes the auction, as the worker does."""
    auction = await db.get(Auction, auction_id)
    assert auction
    auction.ends_at = await db_now(db) - timedelta(seconds=1)
    await db.commit()
    await closing.close(db, auction_id)
    await db.commit()


async def test_only_bids_gives_the_four_newest_bids_then_the_other_two(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 4)
    # An extension between the bids is in the log, but not in the history.
    await db.scalar(select(Auction).where(Auction.id == auction.id).with_for_update())
    await entries.add(db, auction.id, "extended", {"bid": 4, "ends": 0})
    await db.commit()
    for place in (4, 5):
        await bidding.place(
            db, auction.id, bidders[place % 4].id, (place + 1) * 100_00, uuid4()
        )
        await db.commit()

    first = await read_bids(client, auction.id)

    assert [entry["kind"] for entry in first["entries"]] == ["bid"] * 4
    assert [entry["data"]["bid"] for entry in first["entries"]] == [6, 5, 4, 3]
    # The opened entry is 1 and the extension 6, after bid 4.
    assert [entry["seq"] for entry in first["entries"]] == [8, 7, 5, 4]
    assert first["bid_count"] == 6
    assert first["earlier_than"] == 4
    rest = await read_bids(client, auction.id, first["earlier_than"])
    assert [entry["kind"] for entry in rest["entries"]] == ["bid"] * 2
    assert [entry["seq"] for entry in rest["entries"]] == [3, 2]
    # The opened entry is not a bid, so nothing comes after these two.
    assert rest["earlier_than"] is None


async def test_only_bids_on_a_live_lot_holds_no_maximum_or_salt(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 6)

    response = await client.get(f"/api/auctions/{auction.id}/log?only=bids")

    assert response.status_code == 200, response.text
    page = response.json()
    assert page["status"] == "live"
    for entry in page["entries"]:
        assert set(entry) == ENTRY_FIELDS
        assert set(entry["data"]) == BID_FIELDS
    assert {"maximum", "maximum_cents", "salt"}.isdisjoint(keys(page))
    for place in range(1, 7):
        assert str(place * 100_00) not in response.text


async def test_only_bids_on_a_sold_lot_brings_the_reveal_with_the_first_page(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 6)
    await close_now(db, auction.id)

    first = await read_bids(client, auction.id)

    assert first["status"] == "sold"
    # The reveal gives the maximums the history shows. The closed entry is left out.
    assert [entry["kind"] for entry in first["entries"]] == ["revealed"] + ["bid"] * 4
    revealed = first["entries"][0]["data"]["bids"]
    assert [(each["bid"], each["maximum"]) for each in revealed] == [
        (number, number * 100_00) for number in range(1, 7)
    ]
    assert [entry["data"]["bid"] for entry in first["entries"][1:]] == [6, 5, 4, 3]
    rest = await read_bids(client, auction.id, first["earlier_than"])
    assert [entry["data"]["bid"] for entry in rest["entries"]] == [2, 1]
    assert rest["earlier_than"] is None


async def test_only_bids_on_an_unsold_or_scheduled_lot_is_empty(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    unsold = await add_lot(db, seller)
    await close_now(db, unsold.id)
    scheduled_listing = Listing(
        seller_id=seller.id,
        title="Rolleiflex 2.8F",
        description="Planar lens, clean shutter.",
        category="Cameras",
        location="Minneapolis, MN",
        starting_price_cents=90_00,
        length_days=3,
        starts_at=await db_now(db) + timedelta(days=1),
    )
    db.add(scheduled_listing)
    await db.flush()
    await drafts.publish(db, scheduled_listing, {"ready"}, LOT + 1)
    await db.commit()
    scheduled = await db.scalar(
        select(Auction.id).where(Auction.listing_id == scheduled_listing.id)
    )
    assert scheduled

    for auction_id, status in ((unsold.id, "unsold"), (scheduled, "scheduled")):
        page = await read_bids(client, auction_id)
        assert page["status"] == status
        assert page["entries"] == []
        assert page["earlier_than"] is None
