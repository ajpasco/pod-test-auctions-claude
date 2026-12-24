"""The saved file carries what the founder's sample carries (REQ-20): `start` and `price` at the top,
`lot` on every entry and `code` on every bid. The separate verifier reads the app's own files and
fails a changed one as the page does (REQ-10 AC5, REQ-17 AC5)."""

import json
import subprocess
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auctions import closing
from app.db.models import Auction, Bid, User
from app.log import checks
from local import tamper
from tests.auctions.test_bidding import People, people
from tests.auctions.test_closing import end_now, sessions
from tests.log.test_checks import lot
from tests.log.test_public_log import add_lot, bid, bidders, cancel, save_log, seller
from tests.log.test_tampered import LOT, sold
from tests.support.servers import ROOT

__all__ = ["bidders", "lot", "people", "seller", "sessions"]

pytestmark = pytest.mark.anyio

VERIFIER = ROOT / "tools" / "verifier" / "verify.mjs"


def verifier(log: dict[str, Any], folder: Path) -> subprocess.CompletedProcess[str]:
    file = folder / "auction-log.json"
    file.write_text(json.dumps(log), "utf-8")
    return subprocess.run(
        ["node", str(VERIFIER), str(file)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def assert_sealed(saved: dict[str, Any]) -> None:
    text = json.dumps(saved)
    assert "maximum" not in text
    assert "salt" not in text


async def test_a_live_log_gives_start_and_the_current_price_and_no_maximums(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 3)
    saved = await save_log(client, auction.id)
    current = await db.scalar(
        select(Auction.current_price_cents).where(Auction.id == auction.id)
    )
    assert (saved["status"], saved["start"], saved["price"]) == ("live", 80_00, current)
    assert current != 80_00
    assert saved["winner"] is None
    assert_sealed(saved)


async def test_a_scheduled_log_gives_start_and_no_price(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    auction = await add_lot(db, seller, starts_in=timedelta(days=1))
    saved = await save_log(client, auction.id)
    assert (saved["status"], saved["start"], saved["price"]) == (
        "scheduled",
        80_00,
        None,
    )
    assert saved["entries"] == []


async def test_a_cancelled_log_gives_start_and_no_price_and_stays_sealed(
    client: AsyncClient, db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 2)
    await cancel(db, auction.id)
    saved = await save_log(client, auction.id)
    assert (saved["status"], saved["start"], saved["price"]) == (
        "cancelled",
        80_00,
        None,
    )
    assert_sealed(saved)


async def test_an_unsold_log_gives_start_and_no_price(
    client: AsyncClient,
    db: AsyncSession,
    seller: User,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    auction = await add_lot(db, seller)
    await end_now(db, auction.id, timedelta(seconds=1))
    await closing.close_due(sessions)
    saved = await save_log(client, auction.id)
    assert (saved["status"], saved["start"], saved["price"]) == ("unsold", 80_00, None)
    assert checks.check(saved).failed == []


async def test_every_entry_names_its_lot_and_each_code_is_the_bidders_receipt(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    await sold(people, db, lot, sessions)
    saved = await save_log(client, lot)
    assert saved["start"] == 10_000_00
    assert saved["price"] == 12_100_00
    assert {entry["lot"] for entry in saved["entries"]} == {LOT}
    receipts = list(
        await db.scalars(
            select(Bid.receipt_code).where(Bid.auction_id == lot).order_by(Bid.sequence)
        )
    )
    bids = [entry for entry in saved["entries"] if entry["kind"] == "bid"]
    assert [entry["code"] for entry in bids] == receipts
    others = [entry for entry in saved["entries"] if entry["kind"] != "bid"]
    assert {entry["code"] for entry in others} == {None}
    assert checks.check(saved).failed == []


async def test_the_verifier_passes_the_apps_own_sale_with_its_result(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    await sold(people, db, lot, sessions)
    done = verifier(await save_log(client, lot), tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Result verified." in done.stdout
    assert "Winner: Bidder 3" in done.stdout
    assert "Final price: $12,100" in done.stdout
    assert "Fail" not in done.stdout


async def test_the_verifier_fails_a_tampered_log_at_the_entry_the_page_names(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """REQ-17 AC5: one bid changed in the database. The page says "Check failed at bid 2." over
    the log; the verifier names the same check and entry."""
    await sold(people, db, lot, sessions)
    await tamper.change_maximum(db, LOT, bid=2, cents=9_000_00)
    await db.commit()
    done = verifier(await save_log(client, lot), tmp_path)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "Fail  All 3 maximums match their seals" in done.stdout
    assert "Bid 2 doesn’t match its seal." in done.stdout
    assert "Check failed at bid 2." in done.stdout


async def test_the_verifier_on_a_live_log_checks_the_chain_and_claims_no_result(
    client: AsyncClient,
    db: AsyncSession,
    seller: User,
    bidders: list[User],
    tmp_path: Path,
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 3)
    done = verifier(await save_log(client, auction.id), tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Pass  Entries are unbroken and in order" in done.stdout
    assert "still sealed" in done.stdout
    for claim in ("Winner", "Final price", "seals", "Result verified"):
        assert claim not in done.stdout
