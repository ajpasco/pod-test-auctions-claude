"""`python -m app.seed --load-test` makes its auctions through the auction writers (rule 5 of
`rules/fastapi.md`, REQ-16 AC4, BUG-107): each opens through `opening.open` and so has its opened
entry, and each closed one its closed entry from `closing.close`. It still adds 100,000 listings,
and a second run adds nothing. The separate verifier passes their saved logs (REQ-10 AC5)."""

import time
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import ColumnElement, Exists, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Listing, LogEntry
from app.seed import load_test
from tests.log.test_public_log import save_log
from tests.log.test_saved_log import verifier

pytestmark = pytest.mark.anyio

CLOSED = ("sold", "unsold")


def has_entry(kind: str) -> Exists:
    return exists().where(LogEntry.auction_id == Auction.id, LogEntry.kind == kind)


async def count(db: AsyncSession, *where: ColumnElement[bool]) -> int:
    await db.rollback()
    found = await db.scalar(
        select(func.count())
        .select_from(Auction)
        .join(Listing, Listing.id == Auction.listing_id)
        .where(Listing.lot_number >= load_test.FIRST_NUMBER, *where)
    )
    return int(found or 0)


async def totals(db: AsyncSession) -> tuple[int, int, int]:
    await db.rollback()
    listings = await db.scalar(select(func.count()).select_from(Listing))
    auctions = await db.scalar(select(func.count()).select_from(Auction))
    entries = await db.scalar(select(func.count()).select_from(LogEntry))
    return int(listings or 0), int(auctions or 0), int(entries or 0)


async def test_the_load_seed_opens_and_closes_every_auction_through_the_writers(
    db: AsyncSession,
) -> None:
    began = time.monotonic()
    await load_test.main()
    took = time.monotonic() - began
    print(f"The load seed took {took:.0f} seconds.")

    listings, _, _ = await totals(db)
    assert listings >= 100_000
    assert await count(db) == listings
    assert await count(db, ~has_entry("opened")) == 0
    closed = await count(db, Auction.status.in_(CLOSED))
    assert closed > 0
    assert await count(db, Auction.status.in_(CLOSED), ~has_entry("closed")) == 0
    assert await count(db, Auction.status == "live") > 0

    # A second run adds nothing.
    first = await totals(db)
    await load_test.main()
    assert await totals(db) == first


async def test_the_verifier_passes_a_live_and_a_closed_seeded_log(
    client: AsyncClient,
    db: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # A few of them are enough to read two logs.
    monkeypatch.setattr(load_test, "COUNT", 20)
    await load_test.main()
    await db.rollback()
    for state, verdict in (
        ("live", "Entries verified."),
        ("unsold", "Result verified."),
    ):
        auction_id = await db.scalar(
            select(Auction.id).where(Auction.status == state).order_by(Auction.id)
        )
        assert auction_id is not None, state
        done = verifier(await save_log(client, auction_id), tmp_path)
        assert done.returncode == 0, done.stdout + done.stderr
        assert verdict in done.stdout, state
