"""The API and the worker refuse to start with a `SEAL_KEY` that cannot open the seals of a live
auction, so no bid is sealed under a second key and every live auction can still close (REQ-16
AC7, REQ-4 AC4, REQ-10 AC3, BUG-382). With no unrevealed seal, any valid key starts."""

import asyncio
import base64
import os
import subprocess
import sys
from datetime import timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import closing
from app.db.models import Auction, LogEntry, User, WorkerHeartbeat
from tests.auctions.test_extension import ends_in
from tests.log.test_public_log import add_lot, bid, bidders, seller
from tests.support.servers import API, port, running, status, wait_until

__all__ = ["bidders", "seller"]

pytestmark = pytest.mark.anyio

# Valid Fernet keys, other than the one in checks/env.sh that sealed the bids.
OTHER_KEY = base64.urlsafe_b64encode(b"B" * 32).decode()
API_PORT = port(4)
PROCESSES = {
    "api": ("uvicorn", "app.main:app", "--port", str(API_PORT)),
    "worker": ("app.worker",),
}


def start_with(process: str, seal_key: str) -> tuple[int, str]:
    """How the process ends with this key. One that starts anyway is stopped, and reads as 0."""
    try:
        done = subprocess.run(
            [sys.executable, "-m", *PROCESSES[process]],
            cwd=API,
            env={**os.environ, "SEAL_KEY": seal_key},
            capture_output=True,
            text=True,
            timeout=20,
        )
    except subprocess.TimeoutExpired as expired:
        return 0, str(expired.output)
    return done.returncode, done.stdout + done.stderr


async def heartbeats(db: AsyncSession) -> int:
    await db.rollback()
    return int(await db.scalar(select(func.count()).select_from(WorkerHeartbeat)) or 0)


async def both_start(db: AsyncSession, seal_key: str) -> None:
    env = {"SEAL_KEY": seal_key}
    with running(*PROCESSES["api"], env=env):
        wait_until(lambda: status(f"http://127.0.0.1:{API_PORT}/healthz") == 200)
    before = await heartbeats(db)
    with running(*PROCESSES["worker"], env=env) as worker:
        for _ in range(200):
            if await heartbeats(db) > before or worker.poll() is not None:
                break
            await db.rollback()
            await asyncio.sleep(0.1)
        assert worker.poll() is None, "the worker stopped"
        assert await heartbeats(db) > before


@pytest.mark.parametrize("process", PROCESSES)
async def test_a_key_that_cannot_open_a_live_auctions_seals_stops_the_start(
    db: AsyncSession, seller: User, bidders: list[User], process: str
) -> None:
    auction = await add_lot(db, seller)
    await bid(db, auction.id, bidders, 2)
    code, output = start_with(process, OTHER_KEY)
    assert code != 0, f"{process} started"
    assert "SEAL_KEY" in output
    assert "put back the key the backup was made with" in output.lower()
    assert OTHER_KEY not in output
    assert os.environ["SEAL_KEY"] not in output


async def test_the_right_key_starts_both_and_the_auction_closes_with_its_maximums(
    db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    auction = await add_lot(db, seller)
    auction_id = auction.id
    await bid(db, auction_id, bidders, 2)
    await both_start(db, os.environ["SEAL_KEY"])

    end = await ends_in(db, auction_id, timedelta(seconds=3))
    with running(*PROCESSES["worker"]):

        async def closed() -> Auction | None:
            await db.rollback()
            found = await db.scalar(
                select(Auction)
                .where(Auction.id == auction_id, Auction.status == "sold")
                .execution_options(populate_existing=True)
            )
            return found

        for _ in range(300):
            if await closed() is not None:
                break
            await asyncio.sleep(0.1)
        sold = await closed()
        assert sold is not None, "it did not close"
    assert sold.closed_at is not None
    assert end <= sold.closed_at < end + timedelta(seconds=5)
    revealed = await db.scalar(
        select(LogEntry).where(
            LogEntry.auction_id == auction_id, LogEntry.kind == "revealed"
        )
    )
    assert revealed is not None
    assert [shown["maximum"] for shown in revealed.data["bids"]] == [100_00, 200_00]


async def test_another_valid_key_starts_both_with_no_unrevealed_seal(
    db: AsyncSession, seller: User, bidders: list[User]
) -> None:
    # A closed lot, whose seals are all revealed.
    closed = await add_lot(db, seller)
    await bid(db, closed.id, bidders, 2)
    await ends_in(db, closed.id, -timedelta(seconds=1))
    assert await closing.close(db, closed.id)
    await db.commit()
    await both_start(db, OTHER_KEY)
