"""The chained log, its fingerprints and its seals. Node runs the same vectors in
web/tests/fingerprints.test.ts."""

import asyncio
import hashlib
import json
import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import psycopg
import pytest
from cryptography.fernet import Fernet
from pydantic import SecretStr
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, AuctionBidder, Bid, BidSeal, Listing, LogEntry
from app.log import entries, fingerprints, seals
from app.log.errors import LockNotHeld, NotCanonical, UnknownKind, WrongSealKey
from app.settings import get_settings
from tests.support.accounts import add_user
from tests.support.repository import ROOT

pytestmark = pytest.mark.anyio

VECTORS = ROOT / "tests" / "vectors"
FINGERPRINTS = json.loads((VECTORS / "fingerprints.json").read_text("utf-8"))
SEALS = json.loads((VECTORS / "seals.json").read_text("utf-8"))["seals"]
ZEROS = "0" * 64
NOW = datetime(2026, 12, 19, tzinfo=UTC)
# Each auction's listing has its own lot number, which every entry's fingerprint covers (REQ-19 AC2).
FIRST_LOT = 3001


@pytest.fixture
async def sessions() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """Makes sessions, each with a database connection of its own."""
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


@pytest.fixture
async def auction(db: AsyncSession) -> int:
    return await add_auction(db, "Dana Whitfield")


async def add_auction(db: AsyncSession, seller: str) -> int:
    count = await db.scalar(select(func.count()).select_from(Listing))
    listing = Listing(
        seller_id=(await add_user(db, seller)).id, lot_number=FIRST_LOT + (count or 0)
    )
    db.add(listing)
    await db.flush()
    auction = Auction(
        listing_id=listing.id,
        status="live",
        starts_at=NOW,
        ends_at=NOW,
        current_price_cents=100,
    )
    db.add(auction)
    await db.commit()
    return auction.id


async def lock(db: AsyncSession, auction_id: int) -> None:
    await db.execute(
        select(Auction.id).where(Auction.id == auction_id).with_for_update()
    )


async def saved(db: AsyncSession, auction_id: int) -> list[LogEntry]:
    """The auction's committed entries, read back from the database."""
    await db.rollback()
    db.expire_all()
    query = select(LogEntry).where(LogEntry.auction_id == auction_id)
    return list(await db.scalars(query.order_by(LogEntry.sequence)))


def lot_of(auction_id: int) -> int | None:
    """The lot number of the auction's listing, as the database holds it now. None for a draft."""
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        row = connection.execute(
            "SELECT lot_number FROM listings"
            " JOIN auctions ON auctions.listing_id = listings.id WHERE auctions.id = %s",
            (auction_id,),
        ).fetchone()
    return None if row is None else row[0]


def assert_unbroken(log: list[LogEntry], lot: int | None = None) -> None:
    """Each entry follows the one before, and its fingerprint covers its lot: `lot`, or else its
    auction's lot number as the database holds it."""
    if lot is None and log:
        lot = lot_of(log[0].auction_id)
    previous = ZEROS
    for number, entry in enumerate(log, start=1):
        assert entry.sequence == number
        assert entry.previous_fingerprint == previous
        previous = fingerprints.fingerprint(
            previous,
            fingerprints.body(lot=lot, seq=number, kind=entry.kind, data=entry.data),
        )
        assert entry.fingerprint == previous


# The shared vectors


@pytest.mark.parametrize("case", FINGERPRINTS["entries"], ids=lambda case: case["name"])
def test_a_fingerprint_matches_its_vector(case: dict[str, Any]) -> None:
    body = fingerprints.body(
        lot=case["lot"], seq=case["seq"], kind=case["kind"], data=case["data"]
    )
    assert fingerprints.canonical(body) == case["canonical"].encode()
    assert fingerprints.fingerprint(case["previous"], body) == case["hash"]


def test_a_fingerprint_is_the_sha256_of_the_previous_followed_by_the_body() -> None:
    """REQ-19 AC1, worked out here without the app's function."""
    assert FINGERPRINTS["entries"]
    for case in FINGERPRINTS["entries"]:
        joined = case["previous"] + case["canonical"]
        assert hashlib.sha256(joined.encode()).hexdigest() == case["hash"], case["name"]
    first = FINGERPRINTS["entries"][0]
    assert (first["seq"], first["previous"]) == (1, ZEROS)


@pytest.mark.parametrize("previous", ["", "0" * 63, "A" * 64, "g" * 64, None], ids=repr)
def test_a_previous_fingerprint_that_is_not_64_lowercase_hex_is_refused(
    previous: Any,
) -> None:
    with pytest.raises(NotCanonical):
        fingerprints.fingerprint(previous, {"lot": 1})


def test_a_receipt_code_matches_its_vector() -> None:
    assert FINGERPRINTS["receipt_codes"]
    for case in FINGERPRINTS["receipt_codes"]:
        assert fingerprints.receipt_code(case["bid"], case["hash"]) == case["code"]


def test_a_seal_matches_its_vector() -> None:
    assert SEALS
    for case in SEALS:
        assert seals.seal(case["maximum_cents"], case["salt"]) == case["seal"]


def test_the_order_of_keys_changes_nothing() -> None:
    data = {"bidder": 1, "more": {"a": 1, "b": 2}}
    turned = {"more": {"b": 2, "a": 1}, "bidder": 1}
    first, second = (
        fingerprints.fingerprint(
            ZEROS, fingerprints.body(lot=FIRST_LOT, seq=1, kind="bid", data=each)
        )
        for each in (data, turned)
    )
    assert first == second


# Adding entries


async def test_entries_join_the_chain_in_order(db: AsyncSession, auction: int) -> None:
    other = await add_auction(db, "Theo Lind")
    added = []
    await lock(db, auction)
    added.append(await entries.add(db, auction, "opened", {"start": 100}))
    added.append(await entries.add(db, auction, "bid", {"bidder": 1, "bid": 1}))
    await db.commit()
    await lock(db, auction)
    added.append(await entries.add(db, auction, "cancelled", {"reason": 'Zoë "é" 📷'}))
    await db.commit()
    await lock(db, other)
    await entries.add(db, other, "opened", {"start": 200})
    await db.commit()

    fingerprints_given = [entry.fingerprint for entry in added]
    log = await saved(db, auction)
    assert [entry.kind for entry in log] == ["opened", "bid", "cancelled"]
    assert log[2].data == {"reason": 'Zoë "é" 📷'}
    assert [entry.fingerprint for entry in log] == fingerprints_given
    assert_unbroken(log, FIRST_LOT)
    # Another auction has a chain of its own, under its own lot number.
    assert_unbroken(await saved(db, other), FIRST_LOT + 1)


async def test_a_new_auctions_first_entry_follows_64_zeros_and_names_its_lot(
    db: AsyncSession, auction: int
) -> None:
    await lock(db, auction)
    data = {"start": 80_00, "reason": "Déjà vu"}
    added = await entries.add(db, auction, "opened", data)
    await db.commit()
    assert added.previous_fingerprint == ZEROS
    body = {"lot": FIRST_LOT, "seq": 1, "kind": "opened", "data": data}
    text = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert added.fingerprint == hashlib.sha256((ZEROS + text).encode()).hexdigest()


@pytest.mark.parametrize(
    "data",
    [
        *(
            pytest.param(case["data"], id=case["name"])
            for case in FINGERPRINTS["refused"]
        ),
        pytest.param({"price": 780.0}, id="a whole number kept as a float"),
        pytest.param({"time": NOW}, id="a time"),
        pytest.param({"salt": b"salt"}, id="bytes"),
        pytest.param({"more": {1: "one"}}, id="a key that is a number"),
    ],
)
async def test_data_that_cannot_be_canonical_is_refused(
    data: dict[str, Any], db: AsyncSession, auction: int
) -> None:
    await lock(db, auction)
    with pytest.raises(NotCanonical):
        await entries.add(db, auction, "opened", data)
    await db.commit()
    assert await saved(db, auction) == []


async def test_an_unknown_kind_is_refused(db: AsyncSession, auction: int) -> None:
    await lock(db, auction)
    with pytest.raises(UnknownKind):
        await entries.add(db, auction, "changed", {})  # type: ignore[arg-type]
    await db.commit()
    assert await saved(db, auction) == []


async def test_two_writers_at_once_take_turns(
    sessions: async_sessionmaker[AsyncSession], db: AsyncSession, auction: int
) -> None:
    async def write(bidder: int) -> None:
        async with sessions() as session:
            await lock(session, auction)
            await entries.add(session, auction, "bid", {"bidder": bidder})
            await session.commit()

    async with sessions() as first:
        await lock(first, auction)
        await entries.add(first, auction, "bid", {"bidder": 1})
        process = await first.scalar(text("SELECT pg_backend_pid()"))
        second = asyncio.create_task(write(2))
        # The second writer is now waiting in the database for the first.
        waiting = text(
            "SELECT count(*) FROM pg_stat_activity"
            " WHERE CAST(:process AS integer) = ANY(pg_blocking_pids(pid))"
        )
        async with asyncio.timeout(10):
            while not await db.scalar(waiting, {"process": process}):
                # A transaction sees one fixed picture of the activity.
                await db.rollback()
                await asyncio.sleep(0.01)
        assert not second.done()
        await first.commit()
    await second
    log = await saved(db, auction)
    assert [entry.data["bidder"] for entry in log] == [1, 2]
    assert_unbroken(log, FIRST_LOT)

    await asyncio.gather(*(write(bidder) for bidder in range(3, 13)))
    log = await saved(db, auction)
    assert len(log) == 12
    assert_unbroken(log, FIRST_LOT)


async def test_an_entry_without_a_lock_is_refused(
    db: AsyncSession, auction: int
) -> None:
    with pytest.raises(LockNotHeld):
        await entries.add(db, auction, "opened", {})
    await db.commit()
    assert await saved(db, auction) == []


async def test_a_lock_that_has_ended_does_not_count(
    db: AsyncSession, auction: int
) -> None:
    await lock(db, auction)
    await db.commit()
    with pytest.raises(LockNotHeld):
        await entries.add(db, auction, "opened", {})
    await db.commit()
    assert await saved(db, auction) == []


async def test_a_lock_on_another_auction_does_not_count(
    db: AsyncSession, auction: int
) -> None:
    await lock(db, await add_auction(db, "Theo Lind"))
    with pytest.raises(LockNotHeld):
        await entries.add(db, auction, "opened", {})
    await db.commit()
    assert await saved(db, auction) == []


async def test_a_lock_someone_else_holds_does_not_count(
    sessions: async_sessionmaker[AsyncSession], db: AsyncSession, auction: int
) -> None:
    async with sessions() as holder:
        await lock(holder, auction)
        with pytest.raises(LockNotHeld):
            await entries.add(db, auction, "opened", {})
    await db.commit()
    assert await saved(db, auction) == []


LOCK = "SELECT 1 FROM auctions WHERE id = :id FOR UPDATE"
WRITE = "UPDATE auctions SET current_price_cents = 200 WHERE id = :id"
ADD_BIDDER = "INSERT INTO auction_bidders (auction_id, bidder_number) VALUES (:id, 1)"
BEGIN, KEEP, UNDO = "SAVEPOINT a", "RELEASE SAVEPOINT a", "ROLLBACK TO SAVEPOINT a"


@pytest.mark.parametrize(
    ("steps", "held"),
    [
        pytest.param([LOCK.replace("UPDATE", "SHARE")], False, id="share"),
        pytest.param([LOCK.replace("UPDATE", "KEY SHARE")], False, id="key share"),
        pytest.param([ADD_BIDDER], False, id="only a new bidder"),
        pytest.param([BEGIN, LOCK, UNDO], False, id="a lock undone"),
        pytest.param([BEGIN, WRITE, UNDO], False, id="a write undone"),
        pytest.param([LOCK, ADD_BIDDER], True, id="lock, new bidder"),
        pytest.param([ADD_BIDDER, LOCK], True, id="new bidder, lock"),
        pytest.param([LOCK, WRITE], True, id="lock, write"),
        pytest.param([LOCK, BEGIN, WRITE, KEEP], True, id="lock, write kept"),
        pytest.param([LOCK, BEGIN, WRITE, UNDO], True, id="lock, write undone"),
        pytest.param([BEGIN, LOCK, KEEP], True, id="a lock kept"),
        pytest.param([BEGIN, LOCK, WRITE, KEEP], True, id="a lock and write kept"),
    ],
)
async def test_only_the_full_lock_counts(
    steps: list[str], held: bool, db: AsyncSession, auction: int
) -> None:
    for step in steps:
        await db.execute(text(step), {"id": auction} if ":id" in step else {})
    if held:
        await entries.add(db, auction, "opened", {})
        await entries.add(db, auction, "bid", {"bidder": 1})
    else:
        with pytest.raises(LockNotHeld):
            await entries.add(db, auction, "opened", {})
    await db.commit()
    log = await saved(db, auction)
    assert [entry.kind for entry in log] == (["opened", "bid"] if held else [])


# Salts


async def test_a_stored_salt_is_encrypted(db: AsyncSession, auction: int) -> None:
    key = get_settings().seal_key
    salt = seals.new_salt()
    assert len(bytes.fromhex(salt)) == 32
    assert salt != seals.new_salt()

    db.add(AuctionBidder(auction_id=auction, bidder_number=1))
    await db.flush()
    bid = Bid(
        auction_id=auction,
        bidder_number=1,
        maximum_cents=78000,
        sequence=1,
        client_token=UUID(int=1),
        receipt_code="1-a",
        accepted_at=NOW,
    )
    db.add(bid)
    await db.flush()
    db.add(BidSeal(bid_id=bid.id, encrypted_salt=seals.encrypt_salt(salt, key)))
    await db.commit()

    stored = await db.scalar(text("SELECT encrypted_salt FROM bid_seals"))
    assert isinstance(stored, str)
    assert salt not in stored
    assert Fernet(key.get_secret_value()).decrypt(stored).decode() == salt
    assert seals.decrypt_salt(stored, key) == salt

    wrong = SecretStr(Fernet.generate_key().decode())
    with pytest.raises(WrongSealKey):
        seals.decrypt_salt(stored, wrong)
