"""Accepting bids (REQ-3, REQ-4 AC2 and AC3, REQ-10 AC1 to AC3, REQ-12 AC2, REQ-16 AC2)."""

import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import httpx
import psycopg
import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import scheduling
from app.auctions.clock import in_ms
from app.db.models import (
    Auction,
    AuctionBidder,
    Bid,
    BidSeal,
    Listing,
    LogEntry,
    User,
)
from app.log import fingerprints, seals
from app.settings import get_settings
from tests.listings.test_drafts import seller_for
from tests.log.test_chain import assert_unbroken, saved
from tests.support.accounts import add_user
from tests.support.rows import every_row
from tests.support.servers import port, run, running, status, wait_until

pytestmark = pytest.mark.anyio

TOO_FAST = "You're bidding too fast. Wait a minute and try again."
ENDED = "This auction has ended."
AT_LIMIT = "Bidding has reached the $1,000,000 limit, so no higher bid is possible."
HIGHEST = "Your maximum is already $1,000,000, the highest allowed."


@dataclass
class Bidder:
    """What the bid form does for one person."""

    client: AsyncClient
    user_id: int
    headers: dict[str, str]

    async def bid(
        self, auction_id: int, maximum_cents: object, token: UUID | None = None
    ) -> Response:
        return await self.client.post(
            f"/api/auctions/{auction_id}/bids",
            json={
                "maximum_cents": maximum_cents,
                "client_token": str(token or uuid4()),
            },
            headers=self.headers,
        )

    async def accepted(
        self, auction_id: int, maximum_cents: int, token: UUID | None = None
    ) -> dict[str, Any]:
        response = await self.bid(auction_id, maximum_cents, token)
        assert response.status_code == 201, response.text
        answer: dict[str, Any] = response.json()
        return answer


@dataclass
class People:
    """Makes signed-in bidders."""

    client: AsyncClient
    db: AsyncSession
    made: dict[str, Bidder] = field(default_factory=dict)

    async def __call__(self, name: str) -> Bidder:
        if name not in self.made:
            self.made[name] = await bidder_for(
                self.client, self.db, await add_user(self.db, name)
            )
        return self.made[name]


async def bidder_for(client: AsyncClient, db: AsyncSession, user: User) -> Bidder:
    return Bidder(client, user.id, (await seller_for(client, db, user)).headers)


@pytest.fixture
def people(client: AsyncClient, db: AsyncSession) -> People:
    return People(client, db)


@pytest.fixture
async def lot(people: People, db: AsyncSession) -> int:
    """Theo's live auction, with a starting price of $10,000 and no bids."""
    return await add_lot(db, (await people("Theo Lind")).user_id)


async def add_lot(
    db: AsyncSession,
    seller_id: int,
    starting_price_cents: int = 10_000_00,
    starts_at: datetime | None = None,
) -> int:
    listing = Listing(
        seller_id=seller_id,
        starting_price_cents=starting_price_cents,
        length_days=3,
        starts_at=starts_at,
    )
    db.add(listing)
    await db.flush()
    auction = await scheduling.schedule(db, listing)
    await db.commit()
    return auction.id


async def look_again(db: AsyncSession) -> None:
    """Ends the test's transaction. Rows it has read stay as they were, and readable."""
    db.expunge_all()
    await db.rollback()


async def saved_log(db: AsyncSession, auction_id: int) -> list[LogEntry]:
    await look_again(db)
    return await saved(db, auction_id)


async def auction_row(db: AsyncSession, auction_id: int) -> Auction:
    await look_again(db)
    found = await db.get(Auction, auction_id, populate_existing=True)
    assert found
    return found


async def bids(db: AsyncSession, auction_id: int) -> list[Bid]:
    await look_again(db)
    found = await db.scalars(
        select(Bid)
        .where(Bid.auction_id == auction_id)
        .order_by(Bid.sequence)
        .execution_options(populate_existing=True)
    )
    return list(found)


def assert_refused(response: Response, status: int, code: str, message: str) -> None:
    assert (response.status_code, response.json()["code"]) == (status, code)
    assert response.json()["message"] == message


def assert_out_of_range(response: Response, lowest: str) -> None:
    message = f"Enter {lowest} to $1,000,000."
    assert_refused(response, 422, "maximum_out_of_range", message)
    assert response.json()["fields"] == {"maximum_cents": message}


# Lot 1308 and the other sample lots

# The mockup's catalog: each live lot's price and number of bids.
CATALOG = {
    1304: (14_200_00, 31),
    1291: (4_650_00, 26),
    1308: (128_500_00, 47),
    1268: (2_875_00, 19),
    1305: (8_925_00, 22),
    1306: (2_150_00, 14),
    1301: (6_300_00, 17),
    1303: (5_225_00, 24),
    1309: (290_00, 12),
    1307: (1_925_00, 11),
    1310: (385_00, 9),
    1302: (620_00, 8),
}


async def load_samples(client: AsyncClient, db: AsyncSession) -> tuple[Bidder, int]:
    """Loads the sample data. Returns Priya and lot 1308's auction."""
    done = run("bin/sample-data", env=dict(os.environ))
    assert done.returncode == 0, done.stderr
    priya = await db.scalar(select(User).where(User.email == "priya@example.com"))
    auction_id = await db.scalar(
        select(Auction.id).join(Listing).where(Listing.lot_number == 1308)
    )
    assert priya and auction_id
    return await bidder_for(client, db, priya), auction_id


async def test_the_sample_lots_have_the_mockups_bids(
    client: AsyncClient, db: AsyncSession
) -> None:
    _, porsche = await load_samples(client, db)
    now = await db.scalar(select(func.clock_timestamp()))
    assert now
    lots = (
        await db.execute(
            select(Listing, Auction)
            .join(Auction, Auction.listing_id == Listing.id)
            .where(Auction.status == "live")
        )
    ).all()
    assert {
        listing.lot_number: (auction.current_price_cents, auction.bid_count)
        for listing, auction in lots
    } == CATALOG
    for listing, auction in lots:
        found = await bids(db, auction.id)
        assert [bid.sequence for bid in found] == list(range(1, len(found) + 1))
        assert len(found) == auction.bid_count
        times = [bid.accepted_at for bid in found]
        assert times == sorted(times)
        assert auction.starts_at < times[0]
        assert times[-1] < now
        log = await saved_log(db, auction.id)
        assert_unbroken(log)
        assert [entry.kind for entry in log] == ["opened"] + ["bid"] * len(found)
        people = {
            number: user_id
            for number, user_id in await db.execute(
                select(AuctionBidder.bidder_number, AuctionBidder.user_id).where(
                    AuctionBidder.auction_id == auction.id
                )
            )
        }
        assert people.pop(0) == listing.seller_id
        assert listing.seller_id not in people.values()
        assert len(people) > 1

    leading = await db.get(Bid, (await auction_row(db, porsche)).leading_bid_id)
    assert leading
    assert leading.maximum_cents == 129_000_00

    before = await every_row(db)
    assert run("bin/sample-data", env=dict(os.environ)).returncode == 0
    assert await every_row(db) == before


async def test_131000_on_lot_1308_takes_the_lead(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya, porsche = await load_samples(client, db)
    ends_at = (await auction_row(db, porsche)).ends_at
    receipt = await priya.accepted(porsche, 131_000_00)
    assert datetime.fromisoformat(receipt.pop("ends_at")) == ends_at
    code = receipt.pop("receipt_code")
    assert receipt == {
        "bid_number": 48,
        "maximum_cents": 131_000_00,
        "price_cents": 129_500_00,
        "bid_count": 48,
        "is_leading": True,
        "extended": False,
    }
    auction = await auction_row(db, porsche)
    assert (auction.current_price_cents, auction.bid_count) == (129_500_00, 48)
    bid = (await bids(db, porsche))[-1]
    assert (bid.id, bid.receipt_code) == (auction.leading_bid_id, code)


async def test_129000_on_lot_1308_is_accepted_but_outbid(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya, porsche = await load_samples(client, db)
    leader = (await auction_row(db, porsche)).leading_bid_id
    receipt = await priya.accepted(porsche, 129_000_00)
    assert (receipt["bid_number"], receipt["is_leading"]) == (48, False)
    assert receipt["price_cents"] == 129_000_00
    auction = await auction_row(db, porsche)
    assert (auction.current_price_cents, auction.bid_count) == (129_000_00, 48)
    assert auction.leading_bid_id == leader


# Amounts


async def test_the_first_bid_can_equal_the_starting_price(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    before = await every_row(db)
    assert_out_of_range(await priya.bid(lot, 10_000_00 - 1), "$10,000")
    assert await every_row(db) == before
    receipt = await priya.accepted(lot, 10_000_00)
    assert (receipt["bid_number"], receipt["price_cents"]) == (1, 10_000_00)
    assert receipt["is_leading"]


@pytest.mark.parametrize(
    "wrong",
    [
        10_099_99,
        100_000_001,
        12_000_00.5,
        10**30,
        -1,
        0,
        None,
        "abc",
    ],
    ids=str,
)
async def test_a_wrong_amount_is_refused_with_the_lots_range(
    people: People, db: AsyncSession, lot: int, wrong: object
) -> None:
    priya, other = await people("Priya Raman"), await people("Dana Whitfield")
    await other.accepted(lot, 11_000_00)
    before = await every_row(db)
    assert_out_of_range(await priya.bid(lot, wrong), "$10,100")
    assert await every_row(db) == before


async def test_the_range_shows_cents_when_there_are_some(people: People) -> None:
    seller, priya = await people("Theo Lind"), await people("Priya Raman")
    lot = await add_lot(people.db, seller.user_id, 1_234_50)
    assert_out_of_range(await priya.bid(lot, 1), "$1,234.50")


async def test_the_leader_can_raise_but_not_lower_or_repeat(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya, other = await people("Priya Raman"), await people("Dana Whitfield")
    await other.accepted(lot, 10_500_00)
    await priya.accepted(lot, 12_000_00)
    before = await every_row(db)
    for maximum in (12_000_00, 11_000_00):
        assert_out_of_range(await priya.bid(lot, maximum), "$12,000.01")
    assert await every_row(db) == before

    raised = await priya.accepted(lot, 15_000_00)
    assert (raised["bid_number"], raised["is_leading"]) == (3, True)
    # A raise does not move the price.
    assert raised["price_cents"] == 10_600_00
    assert [bid.bidder_number for bid in await bids(db, lot)] == [1, 2, 2]


async def test_a_price_too_near_the_limit_stops_the_bidding(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya, other = await people("Priya Raman"), await people("Dana Whitfield")
    await other.accepted(lot, 999_400_00)
    await priya.accepted(lot, 999_950_00)
    assert (await auction_row(db, lot)).current_price_cents == 999_900_00
    before = await every_row(db)
    for bidder in (other, priya):
        for maximum in (1_000_000_00, 5_00):
            refused = await bidder.bid(lot, maximum)
            assert_refused(refused, 422, "limit_reached", AT_LIMIT)
            assert refused.json()["fields"] == {"maximum_cents": AT_LIMIT}
    assert await every_row(db) == before


async def test_a_leader_at_the_limit_cannot_raise(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya, other = await people("Priya Raman"), await people("Dana Whitfield")
    await priya.accepted(lot, 1_000_000_00)
    before = await every_row(db)
    for maximum in (1_000_000_00, 1_000_000_01):
        refused = await priya.bid(lot, maximum)
        assert_refused(refused, 422, "maximum_already_highest", HIGHEST)
    assert await every_row(db) == before

    # A tie is accepted. It brings the price to the limit, so neither can bid again.
    tied = await other.accepted(lot, 1_000_000_00)
    assert (tied["is_leading"], tied["price_cents"]) == (False, 1_000_000_00)
    before = await every_row(db)
    refused = await other.bid(lot, 1_000_000_00)
    assert_refused(refused, 422, "limit_reached", AT_LIMIT)
    refused = await priya.bid(lot, 1_000_000_00)
    assert_refused(refused, 422, "maximum_already_highest", HIGHEST)
    assert await every_row(db) == before


# Who may bid, and when


async def test_the_seller_is_refused(
    people: People, db: AsyncSession, lot: int
) -> None:
    before = await every_row(db)
    assert_refused(
        await (await people("Theo Lind")).bid(lot, 12_000_00),
        403,
        "own_listing",
        "You can't bid on your own listing.",
    )
    assert await every_row(db) == before


async def test_a_visitor_is_refused(people: People, db: AsyncSession, lot: int) -> None:
    headers = {"Origin": (await people("Priya Raman")).headers["Origin"]}
    before = await every_row(db)
    refused = await Bidder(people.client, 0, headers).bid(lot, 12_000_00)
    assert_refused(refused, 401, "not_signed_in", "Sign in to continue.")
    assert await every_row(db) == before


@pytest.mark.parametrize(
    ("column", "value", "code", "message"),
    [
        (
            "email_confirmed_at",
            None,
            "email_not_confirmed",
            "Confirm your email to bid or sell.",
        ),
        (
            "suspended_at",
            func.now(),
            "account_suspended",
            "Your account is suspended.",
        ),
    ],
)
async def test_an_unconfirmed_or_suspended_account_is_refused(
    people: People,
    db: AsyncSession,
    lot: int,
    column: str,
    value: object,
    code: str,
    message: str,
) -> None:
    priya = await people("Priya Raman")
    await db.execute(
        update(User).where(User.id == priya.user_id).values({column: value})
    )
    await db.commit()
    before = await every_row(db)
    assert_refused(await priya.bid(lot, 12_000_00), 403, code, message)
    assert await every_row(db) == before


async def test_an_admins_bid_is_refused(
    people: People, db: AsyncSession, lot: int
) -> None:
    """REQ-11 AC2: no admin can create, change or delete a bid (BUG-185)."""
    dana = await people("Dana Whitfield")
    await db.execute(update(User).where(User.id == dana.user_id).values(is_admin=True))
    await db.commit()
    before = await every_row(db)
    assert_refused(
        await dana.bid(lot, 12_000_00), 403, "admin_cannot_bid", "Admins can't bid."
    )
    assert await every_row(db) == before


async def test_a_request_from_another_page_is_refused(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    before = await every_row(db)
    for name in ("Origin", "X-CSRF-Token"):
        headers = {key: value for key, value in priya.headers.items() if key != name}
        refused = await Bidder(people.client, 0, headers).bid(lot, 12_000_00)
        assert refused.status_code == 403
    assert await every_row(db) == before


async def test_a_scheduled_lot_takes_no_bid(people: People, db: AsyncSession) -> None:
    seller, priya = await people("Theo Lind"), await people("Priya Raman")
    now = await db.scalar(select(func.now()))
    assert now
    lot = await add_lot(db, seller.user_id, starts_at=now + timedelta(days=1))
    before = await every_row(db)
    assert_refused(
        await priya.bid(lot, 12_000_00),
        409,
        "bidding_not_open",
        "Bidding opens when the auction starts.",
    )
    assert await every_row(db) == before


@pytest.mark.parametrize("state", ["sold", "unsold"])
async def test_a_closed_lot_takes_no_bid(
    people: People, db: AsyncSession, lot: int, state: str
) -> None:
    priya = await people("Priya Raman")
    await db.execute(update(Auction).values(status=state))
    await db.commit()
    before = await every_row(db)
    assert_refused(await priya.bid(lot, 12_000_00), 409, "auction_ended", ENDED)
    assert await every_row(db) == before


async def test_a_cancelled_lot_takes_no_bid(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    await db.execute(update(Auction).values(status="cancelled"))
    await db.commit()
    before = await every_row(db)
    assert_refused(
        await priya.bid(lot, 12_000_00),
        409,
        "auction_cancelled",
        "This auction was cancelled.",
    )
    assert await every_row(db) == before


async def test_the_database_clock_ends_the_bidding_before_the_close(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    token = uuid4()
    first = await priya.accepted(lot, 12_000_00, token)
    # Nothing has closed it yet, so its status is still live.
    await db.execute(update(Auction).values(ends_at=func.clock_timestamp()))
    await db.commit()
    before = await every_row(db)
    assert_refused(await priya.bid(lot, 13_000_00), 409, "auction_ended", ENDED)
    # A bid accepted in time still has its receipt.
    again = await priya.accepted(lot, 12_000_00, token)
    assert again["receipt_code"] == first["receipt_code"]
    assert await every_row(db) == before


async def test_an_unknown_auction_is_not_found(people: People, lot: int) -> None:
    refused = await (await people("Priya Raman")).bid(lot + 1, 12_000_00)
    assert (refused.status_code, refused.json()["code"]) == (404, "auction_not_found")


# Retries and the limit of 20 bids in any 60 seconds


async def test_a_repeated_token_returns_the_first_receipt(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya, other = await people("Priya Raman"), await people("Dana Whitfield")
    token = uuid4()
    first = await priya.accepted(lot, 12_000_00, token)
    before = await every_row(db)
    assert await priya.accepted(lot, 12_000_00, token) == first
    assert await every_row(db) == before

    # Later bids change neither the receipt nor whose it is: a token is one person's own.
    theirs = await other.accepted(lot, 14_000_00, token)
    assert theirs["bid_number"] == 2
    before = await every_row(db)
    assert await priya.accepted(lot, 12_000_00, token) == first
    assert await every_row(db) == before


async def set_ages(db: AsyncSession, seconds: list[float]) -> None:
    """Makes the accepted bids, oldest first, this old."""
    rows = list(await db.scalars(select(Bid.id).order_by(Bid.id)))
    for bid_id, age in zip(rows, seconds, strict=True):
        await db.execute(
            update(Bid)
            .where(Bid.id == bid_id)
            .values(accepted_at=func.clock_timestamp() - timedelta(seconds=age))
        )
    await db.commit()


async def test_the_21st_bid_in_60_seconds_is_refused(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    # The limit is on the account, whichever lots it bids on.
    second = await add_lot(db, (await people("Theo Lind")).user_id)
    token = uuid4()
    first = await priya.accepted(lot, 12_000_00, token)
    for number in range(1, 20):
        # A refused bid does not count.
        assert (await priya.bid(lot, 1)).status_code == 422
        await priya.accepted(second if number % 2 else lot, (12_000 + number) * 100)
    before = await every_row(db)
    for auction_id in (lot, second):
        refused = await priya.bid(auction_id, 20_000_00)
        assert_refused(refused, 429, "too_many_bids", TOO_FAST)
    assert await priya.accepted(lot, 12_000_00, token) == first
    assert await every_row(db) == before
    # Nobody else is slowed.
    await (await people("Dana Whitfield")).accepted(lot, 20_000_00)


async def test_the_limit_covers_any_60_seconds_not_each_minute(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya = await people("Priya Raman")
    for number in range(20):
        await priya.accepted(lot, (12_000 + number) * 100)
    # 20 late in one minute, then one early in the next.
    await set_ages(db, [55, *[5] * 19])
    refused = await priya.bid(lot, 20_000_00)
    assert_refused(refused, 429, "too_many_bids", TOO_FAST)
    # Once the oldest is 60 seconds old, there is room for one more and no second.
    await set_ages(db, [60, *[5] * 19])
    await priya.accepted(lot, 20_000_00)
    refused = await priya.bid(lot, 21_000_00)
    assert_refused(refused, 429, "too_many_bids", TOO_FAST)


# What others can read


async def test_each_bid_is_sealed_in_the_log_under_a_number(
    people: People, db: AsyncSession, lot: int
) -> None:
    priya, other = await people("Priya Raman"), await people("Dana Whitfield")
    receipts = [
        await priya.accepted(lot, 12_000_00),
        await other.accepted(lot, 13_000_00),
        await priya.accepted(lot, 14_000_00),
    ]
    log = await saved_log(db, lot)
    assert_unbroken(log)
    assert [entry.kind for entry in log] == ["opened", "bid", "bid", "bid"]
    for number, bidder, bid, entry, receipt in zip(
        (1, 2, 3), (1, 2, 1), await bids(db, lot), log[1:], receipts, strict=True
    ):
        sealed = await db.get(BidSeal, bid.id)
        assert sealed
        assert sealed.revealed_at is None
        salt = seals.decrypt_salt(sealed.encrypted_salt, get_settings().seal_key)
        assert entry.data == {
            "bid": number,
            "bidder": bidder,
            "time": in_ms(bid.accepted_at),
            "seal": seals.seal(bid.maximum_cents, salt),
        }
        assert bid.accepted_at.microsecond % 1000 == 0
        code = fingerprints.receipt_code(number, entry.fingerprint)
        assert code == bid.receipt_code == receipt["receipt_code"]
    numbers = await db.execute(
        select(AuctionBidder.bidder_number, AuctionBidder.user_id).order_by(
            AuctionBidder.bidder_number
        )
    )
    theo = await people("Theo Lind")
    assert [tuple(row) for row in numbers] == [
        (0, theo.user_id),
        (1, priya.user_id),
        (2, other.user_id),
    ]


async def test_the_maximum_is_in_no_log_and_no_notice(
    people: People, db: AsyncSession, lot: int, tmp_path: Path
) -> None:
    priya = await people("Priya Raman")
    log = tmp_path / "api.log"
    address = f"http://127.0.0.1:{port(3)}"
    async with await psycopg.AsyncConnection.connect(
        os.environ["DATABASE_URL"], autocommit=True
    ) as listener:
        await listener.execute("LISTEN auction_events")
        with running("uvicorn", "app.main:app", "--port", str(port(3)), log=log):
            wait_until(lambda: status(f"{address}/healthz") == 200)
            async with httpx.AsyncClient(base_url=address) as browser:
                there = Bidder(browser, priya.user_id, priya.headers)
                await there.accepted(lot, 987_654_32)
                assert (await there.bid(lot, 876_543_21)).status_code == 422
                assert (await there.bid(lot, 765432.19)).status_code == 422
        # The refused bids sent none.
        notices = [notice.payload async for notice in listener.notifies(timeout=1)]
    assert len(notices) == 1
    assert json.loads(notices[0]) == {"auction_id": lot}

    written = log.read_text()
    assert f'"path": "/api/auctions/{lot}/bids"' in written
    (entry,) = await db.scalars(select(LogEntry).where(LogEntry.kind == "bid"))
    for text in (written, json.dumps(entry.data), notices[0]):
        for private in ("98765432", "987,654", "987654", "876543", "765432"):
            assert private not in text
        assert "Priya" not in text
