"""The Python copy of the checks the verify page runs (REQ-10 AC4, AC5). Node runs the same shared
logs in web/tests/verify.test.ts, so both copies give the same answers."""

import json
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auctions import closing
from app.db.models import Auction, Listing
from app.log import checks
from app.log.fingerprints import FIRST_PREVIOUS, fingerprint
from app.log.seals import seal
from tests.auctions.test_bidding import People, lot, people
from tests.auctions.test_closing import end_now, sessions
from tests.support.repository import ROOT

__all__ = ["lot", "people", "sessions"]

pytestmark = pytest.mark.anyio

SHARED = sorted((ROOT / "tests" / "vectors" / "auctions").glob("*.json"))
NAMES = ["chain", "seals", "rules", "late", "seller"]


def shared(name: str) -> dict[str, Any]:
    found: dict[str, Any] = json.loads(
        (ROOT / "tests" / "vectors" / "auctions" / f"{name}.json").read_text("utf-8")
    )
    return found


def result(verdict: checks.Verdict) -> dict[str, Any]:
    return {
        "failed": verdict.failed,
        "bids": verdict.bids,
        "winner": verdict.winner,
        "price": verdict.price,
        "winning_maximum": verdict.winning_maximum,
        "runner_up_maximum": verdict.runner_up_maximum,
        "increment": verdict.increment,
        "final_fingerprint": verdict.final_fingerprint,
    }


def test_the_checks_are_the_five_the_page_shows_in_its_order() -> None:
    assert list(checks.CHECKS) == NAMES


def test_every_shared_log_is_here() -> None:
    names = {file.stem for file in SHARED}
    assert {
        "technics",
        "no-bids",
        "one-bidder",
        "extensions-ties-raise",
        "bad-changed",
        "bad-missing",
        "bad-swapped",
        "bad-late",
        "bad-salt",
        "bad-price",
        "bad-seller",
    } <= names


@pytest.mark.parametrize("file", SHARED, ids=lambda file: file.stem)
def test_each_shared_log_gives_the_expected_checks_and_result(file: Any) -> None:
    case = json.loads(file.read_text("utf-8"))
    assert result(checks.check(case["log"])) == case["expected"], case["name"]


def test_the_technics_sale_passes_all_five_with_its_result() -> None:
    verdict = checks.check(shared("technics")["log"])
    assert verdict.failed == []
    assert verdict.passed
    assert (verdict.winner, verdict.price) == (4, 780_00)
    assert (verdict.winning_maximum, verdict.runner_up_maximum) == (790_00, 770_00)
    assert verdict.increment == 10_00
    assert verdict.bids == 9


def test_a_lot_with_no_bids_passes_with_no_winner() -> None:
    verdict = checks.check(shared("no-bids")["log"])
    assert verdict.failed == []
    assert (verdict.winner, verdict.price, verdict.bids) == (None, None, 0)


def test_one_bidder_wins_at_the_starting_price_with_no_runner_up() -> None:
    verdict = checks.check(shared("one-bidder")["log"])
    assert verdict.failed == []
    assert verdict.price == 250_00
    assert verdict.runner_up_maximum is None
    assert verdict.increment is None


@pytest.mark.parametrize(
    ("name", "failed"),
    [
        ("bad-changed", ["chain"]),
        ("bad-missing", ["chain"]),
        ("bad-swapped", ["chain"]),
        ("bad-late", ["late"]),
        ("bad-salt", ["seals"]),
        ("bad-price", ["rules"]),
        ("bad-seller", ["seller"]),
    ],
)
def test_each_spoiled_log_fails_the_right_check(name: str, failed: list[str]) -> None:
    assert checks.check(shared(name)["log"]).failed == failed


def test_a_recorded_result_that_differs_from_the_closed_entry_fails_the_rules() -> None:
    log = shared("technics")["log"]
    log["winner"] = 3
    assert checks.check(log).failed == ["rules"]


def test_a_log_that_never_closed_fails_the_chain() -> None:
    log = shared("no-bids")["log"]
    log["entries"] = log["entries"][:-1]
    assert "chain" in checks.check(log).failed


def test_an_extension_the_bids_do_not_give_fails_the_end_check() -> None:
    log = shared("extensions-ties-raise")["log"]
    for entry in log["entries"]:
        if entry["kind"] == "extended":
            entry["data"]["ends"] += 60_000
    # Fingerprinted again, so that only the end check can catch it.
    previous = FIRST_PREVIOUS
    for entry in log["entries"]:
        entry["previous"] = previous
        entry["hash"] = previous = fingerprint(
            seq=entry["seq"], kind=entry["kind"], data=entry["data"], previous=previous
        )
    assert checks.check(log).failed == ["late"]


def test_nonsense_fails_every_check_without_raising() -> None:
    verdict = checks.check({"entries": [{"seq": "one"}]})
    assert verdict.failed == NAMES


# The app's own closed logs


async def published(db: AsyncSession, auction_id: int) -> None:
    """Gives the auction's listing a lot number, as publishing does, so its log is public."""
    listing = select(Auction.listing_id).where(Auction.id == auction_id)
    await db.execute(
        update(Listing)
        .where(Listing.id == listing.scalar_subquery())
        .values(
            status="published",
            lot_number=3001,
            title="Leica M6 Classic",
            description="1986 body in black chrome.",
            category="Cameras",
            location="Minneapolis, MN",
            published_at=func.now(),
        )
    )
    await db.commit()


async def test_a_sale_the_app_closed_passes_and_its_file_holds_maximums_and_salts(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    priya, dana = await people("Priya Raman"), await people("Dana Whitfield")
    await priya.accepted(lot, 12_000_00)
    await dana.accepted(lot, 13_000_00)
    await priya.accepted(lot, 12_900_00)
    await end_now(db, lot, timedelta(seconds=1))
    await closing.close_due(sessions)
    await published(db, lot)

    response = await client.get(f"/api/auctions/{lot}/log/file")
    assert response.status_code == 200, response.text
    saved = json.loads(response.text)
    assert (saved["winner"], saved["price"]) == (2, 13_000_00)
    revealed = next(each for each in saved["entries"] if each["kind"] == "revealed")
    bids = [each for each in saved["entries"] if each["kind"] == "bid"]
    assert [each["maximum"] for each in revealed["data"]["bids"]] == [
        12_000_00,
        13_000_00,
        12_900_00,
    ]
    for shown, bid in zip(revealed["data"]["bids"], bids, strict=True):
        assert seal(shown["maximum"], shown["salt"]) == bid["data"]["seal"]

    verdict = checks.check(saved)
    assert verdict.failed == []
    assert (verdict.winner, verdict.price) == (2, 13_000_00)
    assert (verdict.winning_maximum, verdict.runner_up_maximum) == (
        13_000_00,
        12_900_00,
    )


async def test_a_recorded_winner_the_log_does_not_give_fails_the_rules(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    """BUG-164: the file's winner and price are what the app records, not the closed entry's, so
    a row changed without its log fails the rules check (REQ-10 AC11)."""
    from app.db.models import Bid

    priya, dana = await people("Priya Raman"), await people("Dana Whitfield")
    await priya.accepted(lot, 12_000_00)
    await dana.accepted(lot, 13_000_00)
    await end_now(db, lot, timedelta(seconds=1))
    await closing.close_due(sessions)
    await published(db, lot)
    priya_bid = select(Bid.id).where(Bid.auction_id == lot, Bid.bidder_number == 1)
    await db.execute(
        update(Auction)
        .where(Auction.id == lot)
        .values(leading_bid_id=priya_bid.scalar_subquery(), current_price_cents=90_00)
    )
    await db.commit()

    response = await client.get(f"/api/auctions/{lot}/log/file")
    assert response.status_code == 200, response.text
    saved = json.loads(response.text)
    closed = next(each for each in saved["entries"] if each["kind"] == "closed")
    assert (closed["data"]["winner"], closed["data"]["price"]) == (2, 12_100_00)
    assert (saved["winner"], saved["price"]) == (1, 90_00)
    assert checks.check(saved).failed == ["rules"]


async def test_an_unsold_lot_the_app_closed_passes_with_no_winner(
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    await end_now(db, lot, timedelta(seconds=1))
    await closing.close_due(sessions)
    await published(db, lot)

    response = await client.get(f"/api/auctions/{lot}/log/file")
    saved = json.loads(response.text)
    assert (saved["status"], saved["winner"], saved["price"]) == ("unsold", None, None)
    verdict = checks.check(saved)
    assert verdict.failed == []
    assert (verdict.winner, verdict.bids) == (None, 0)
