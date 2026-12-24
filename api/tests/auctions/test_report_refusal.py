"""The support address on a refused bid, and nowhere else (REQ-18 AC1 to AC3, rule 25)."""

from datetime import timedelta
from typing import Any
from uuid import uuid4

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, User
from app.settings import get_settings
from tests.auctions.test_bidding import Bidder, People, add_lot

pytestmark = pytest.mark.anyio

SUPPORT = get_settings().support_email


@pytest.fixture
def people(client: AsyncClient, db: AsyncSession) -> People:
    return People(client, db)


@pytest.fixture
async def lot(people: People, db: AsyncSession) -> int:
    """Theo's live auction, with a starting price of $10,000 and no bids."""
    return await add_lot(db, (await people("Theo Lind")).user_id)


def assert_reported(response: Response, status: int, code: str) -> dict[str, Any]:
    """A refusal with its own code and message, and the address to report it to."""
    answer: dict[str, Any] = response.json()
    assert (response.status_code, answer.get("code")) == (status, code), response.text
    assert answer["message"]
    assert answer["support_email"] == SUPPORT
    return answer


def assert_no_address(response: Response) -> None:
    assert 400 <= response.status_code < 500, response.text
    assert "support_email" not in response.json()


async def set_user(db: AsyncSession, user_id: int, **values: object) -> None:
    await db.execute(update(User).where(User.id == user_id).values(**values))
    await db.commit()


async def set_auction(db: AsyncSession, **values: object) -> None:
    await db.execute(update(Auction).values(**values))
    await db.commit()


# Each refusal REQ-18 AC1 names


@pytest.mark.parametrize("state", ["sold", "unsold"])
async def test_an_ended_auction_gives_the_address(
    people: People, db: AsyncSession, lot: int, state: str
) -> None:
    await set_auction(db, status=state)
    priya = await people("Priya Raman")
    assert_reported(await priya.bid(lot, 12_000_00), 409, "auction_ended")


async def test_a_cancelled_auction_gives_the_address(
    people: People, db: AsyncSession, lot: int
) -> None:
    await set_auction(db, status="cancelled")
    priya = await people("Priya Raman")
    assert_reported(await priya.bid(lot, 12_000_00), 409, "auction_cancelled")


async def test_bidding_not_open_gives_the_address(
    people: People, db: AsyncSession
) -> None:
    seller, priya = await people("Theo Lind"), await people("Priya Raman")
    now = await db.scalar(select(func.now()))
    assert now
    lot = await add_lot(db, seller.user_id, starts_at=now + timedelta(days=1))
    assert_reported(await priya.bid(lot, 12_000_00), 409, "bidding_not_open")


async def test_the_own_listing_gives_the_address(people: People, lot: int) -> None:
    theo = await people("Theo Lind")
    assert_reported(await theo.bid(lot, 12_000_00), 403, "own_listing")


async def test_bidding_too_fast_gives_the_address(people: People, lot: int) -> None:
    priya = await people("Priya Raman")
    for number in range(20):
        await priya.accepted(lot, (12_000 + number) * 100)
    assert_reported(await priya.bid(lot, 20_000_00), 429, "too_many_bids")


async def test_a_moved_price_gives_the_address(people: People, lot: int) -> None:
    priya, dana = await people("Priya Raman"), await people("Dana Whitfield")
    await dana.accepted(lot, 15_000_00)
    await priya.accepted(lot, 20_000_00)
    answer = assert_reported(
        await dana.bid(lot, 15_100_00), 422, "maximum_out_of_range"
    )
    assert answer["fields"] == {"maximum_cents": answer["message"]}


async def test_the_limit_and_a_maximum_at_it_give_the_address(
    people: People, lot: int
) -> None:
    priya, dana = await people("Priya Raman"), await people("Dana Whitfield")
    await priya.accepted(lot, 1_000_000_00)
    assert_reported(await priya.bid(lot, 1_000_000_00), 422, "maximum_already_highest")
    await dana.accepted(lot, 1_000_000_00)
    assert_reported(await dana.bid(lot, 1_000_000_00), 422, "limit_reached")


async def test_an_unconfirmed_email_gives_the_address(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    await set_user(db, priya.user_id, email_confirmed_at=None)
    assert_reported(await priya.bid(lot, 12_000_00), 403, "email_not_confirmed")


async def test_a_suspended_account_gives_the_address(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    await set_user(db, priya.user_id, suspended_at=func.now())
    assert_reported(await priya.bid(lot, 12_000_00), 403, "account_suspended")


# The endpoint's other answers


@pytest.mark.parametrize(
    "body",
    [
        {"maximum_cents": 12_000_00, "client_token": "not-a-token"},
        {"maximum_cents": 12_000_00},
        {"client_token": str(uuid4())},
    ],
)
async def test_a_body_the_endpoint_will_not_take_gives_the_address(
    people: People, lot: int, body: dict[str, object]
) -> None:
    priya = await people("Priya Raman")
    response = await priya.client.post(
        f"/api/auctions/{lot}/bids", json=body, headers=priya.headers
    )
    assert_reported(response, 422, "invalid_fields")


async def test_a_request_from_another_page_gives_the_address(
    people: People, lot: int
) -> None:
    priya = await people("Priya Raman")
    headers = {k: v for k, v in priya.headers.items() if k != "X-CSRF-Token"}
    response = await Bidder(people.client, 0, headers).bid(lot, 12_000_00)
    assert response.status_code == 403
    assert response.json()["support_email"] == SUPPORT


async def test_an_ended_session_gives_no_address(people: People, lot: int) -> None:
    headers = {"Origin": (await people("Priya Raman")).headers["Origin"]}
    refused = await Bidder(people.client, 0, headers).bid(lot, 12_000_00)
    assert (refused.status_code, refused.json()["code"]) == (401, "not_signed_in")
    assert_no_address(refused)


async def test_an_accepted_bid_gives_no_address(people: People, lot: int) -> None:
    answer = await (await people("Priya Raman")).accepted(lot, 12_000_00)
    assert "support_email" not in answer


# Every other endpoint


async def test_other_endpoints_never_give_the_address(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    client = people.client
    assert_no_address(await client.get("/api/lots/999999"))
    assert_no_address(await client.get("/api/lots/not-a-number"))
    assert_no_address(
        await client.post("/api/listing-drafts", headers={"Origin": "http://x.test"})
    )
    # The same confirmed-email and suspension checks, on another endpoint.
    await set_user(db, priya.user_id, email_confirmed_at=None)
    refused = await client.post("/api/listing-drafts", headers=priya.headers)
    assert refused.json()["code"] == "email_not_confirmed"
    assert_no_address(refused)
    await set_user(
        db, priya.user_id, email_confirmed_at=func.now(), suspended_at=func.now()
    )
    refused = await client.post("/api/listing-drafts", headers=priya.headers)
    assert refused.json()["code"] == "account_suspended"
    assert_no_address(refused)
