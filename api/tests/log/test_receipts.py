"""Finding a bid by its receipt code, and a bidder's own saved receipts (REQ-10 AC6, AC8, AC10 and
AC13, REQ-3 AC12). Anyone may look a code up; the answer names no one, and a maximum stays sealed
from everyone but its bidder until the close."""

from datetime import timedelta
from typing import Any
from urllib.parse import quote
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auctions import bidding, closing
from app.db.models import User
from app.log.fingerprints import receipt_code
from tests.auctions.test_closing import end_now, sessions
from tests.log.test_public_log import (
    LOT,
    add_lot,
    bidders,
    cancel,
    keys,
    read_whole_log,
    seller,
)
from tests.support.accounts import sign_in

__all__ = ["bidders", "seller", "sessions"]

pytestmark = pytest.mark.anyio

NOT_FOUND = "No receipt matches that code. Check it and try again."
RECEIPT_FIELDS = {
    "auction_id",
    "lot_number",
    "title",
    "status",
    "ends_at",
    "bid_number",
    "code",
    "accepted_at",
    "entry",
    "maximum_cents",
}


async def place(
    db: AsyncSession, auction_id: int, user: User, maximum_cents: int
) -> str:
    """A bid, committed. Gives its receipt code."""
    receipt = await bidding.place(db, auction_id, user.id, maximum_cents, uuid4())
    await db.commit()
    return receipt.receipt_code


async def look_up(
    client: AsyncClient, code: str, headers: dict[str, str] | None = None
) -> Any:
    return await client.get(f"/api/receipts/{quote(code, safe='')}", headers=headers)


async def found(
    client: AsyncClient, code: str, headers: dict[str, str] | None = None
) -> dict[str, Any]:
    response = await look_up(client, code, headers)
    assert response.status_code == 200, response.text
    answer: dict[str, Any] = response.json()
    return answer


async def test_a_visitor_finds_a_live_bid_with_its_entry_and_no_maximum(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await place(db, auction.id, bidders[0], 120_00)
    code = await place(db, auction.id, bidders[1], 150_00)

    receipt = await found(client, code)

    assert set(receipt) == RECEIPT_FIELDS
    assert receipt["auction_id"] == auction.id
    assert receipt["lot_number"] == LOT
    assert receipt["title"] == "Leica M6 Classic"
    assert receipt["status"] == "live"
    assert receipt["bid_number"] == 2
    assert receipt["code"] == code
    assert receipt["maximum_cents"] is None
    # The entry is the bid's own in the public log, and its code is that entry's.
    entry = receipt["entry"]
    assert entry["kind"] == "bid"
    assert entry["data"]["bid"] == 2
    assert receipt_code(2, entry["hash"]) == code
    log = await read_whole_log(client, auction.id)
    assert entry in log
    # Nobody's maximum, salt or name is in the answer.
    assert {"maximum", "salt"}.isdisjoint(keys(receipt))
    for user in bidders:
        assert user.display_name not in str(receipt)
        assert user.email not in str(receipt)


async def test_the_bidder_sees_their_own_maximum_and_another_bidders_stays_sealed(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    mine = await place(db, auction.id, bidders[0], 131_000_00)
    theirs = await place(db, auction.id, bidders[1], 95_00)
    headers = await sign_in(db, bidders[0])

    assert (await found(client, mine, headers))["maximum_cents"] == 131_000_00
    other = await found(client, theirs, headers)
    assert other["maximum_cents"] is None
    assert {"maximum", "salt"}.isdisjoint(keys(other))


async def test_a_code_with_spaces_around_it_or_capital_letters_is_found(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    code = await place(db, auction.id, bidders[0], 120_00)

    for typed in (f"  {code} ", code.upper(), f"\t{code.upper()}\n"):
        assert (await found(client, typed))["code"] == code, typed


async def test_an_unknown_code_is_refused_with_the_prds_message(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    code = await place(db, auction.id, bidders[0], 120_00)
    wrong = code[:-1] + ("0" if code[-1] != "0" else "1")

    for typed in (wrong, "48-7c1e09ab42d9", "not a code", "9999-"):
        response = await look_up(client, typed)
        assert response.status_code == 404, typed
        assert response.json()["code"] == "receipt_not_found"
        assert response.json()["message"] == NOT_FOUND
        assert "support_email" not in response.json()


async def test_a_cancelled_auctions_code_is_found_with_its_maximum_sealed(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    code = await place(db, auction.id, bidders[0], 120_00)
    await cancel(db, auction.id)

    receipt = await found(client, code)
    assert receipt["status"] == "cancelled"
    assert receipt["maximum_cents"] is None
    assert {"maximum", "salt"}.isdisjoint(keys(receipt))


async def test_a_closed_auctions_code_is_found_once_its_maximums_are_revealed(
    client: AsyncClient,
    db: AsyncSession,
    seller: User,
    bidders: list[User],
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    auction = await add_lot(db, seller)
    losing = await place(db, auction.id, bidders[0], 120_00)
    winning = await place(db, auction.id, bidders[1], 150_00)
    await end_now(db, auction.id, timedelta(seconds=1))
    await closing.close_due(sessions)

    lost = await found(client, losing)
    won = await found(client, winning)
    assert (lost["status"], won["status"]) == ("sold", "sold")
    assert (lost["bid_number"], won["bid_number"]) == (1, 2)
    # Once revealed in the log, a maximum is no secret.
    assert (lost["maximum_cents"], won["maximum_cents"]) == (120_00, 150_00)


async def test_a_signed_in_bidder_gets_their_own_receipts_newest_first(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    first = await place(db, auction.id, bidders[0], 120_00)
    await place(db, auction.id, bidders[1], 130_00)
    second = await place(db, auction.id, bidders[0], 200_00)

    response = await client.get("/api/receipts", headers=await sign_in(db, bidders[0]))

    assert response.status_code == 200, response.text
    assert response.json() == {
        "receipts": [
            {"code": second, "lot_number": LOT, "title": "Leica M6 Classic"},
            {"code": first, "lot_number": LOT, "title": "Leica M6 Classic"},
        ]
    }


async def test_another_account_gets_only_its_own_receipts(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await place(db, auction.id, bidders[0], 120_00)
    theirs = await place(db, auction.id, bidders[1], 130_00)

    response = await client.get("/api/receipts", headers=await sign_in(db, bidders[1]))

    assert [each["code"] for each in response.json()["receipts"]] == [theirs]


async def test_a_signed_in_user_with_no_bids_has_no_saved_receipts(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await place(db, auction.id, bidders[0], 120_00)

    response = await client.get("/api/receipts", headers=await sign_in(db, bidders[2]))

    assert response.status_code == 200, response.text
    assert response.json() == {"receipts": []}


async def test_a_visitor_has_no_saved_receipts_to_ask_for(client: AsyncClient) -> None:
    response = await client.get("/api/receipts")
    assert (response.status_code, response.json()["code"]) == (401, "not_signed_in")
