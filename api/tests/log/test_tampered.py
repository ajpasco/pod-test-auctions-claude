"""The local-only tamper command spoils one closed auction's log or recorded result, so anyone can
see a failed check (STR-34, REQ-10 AC11). The checks then fail as the page will show them."""

import json
import os
import subprocess
import sys
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auctions import closing
from app.db.models import LogEntry
from app.log import checks
from local import tamper
from tests.auctions.test_bidding import People, lot, people
from tests.auctions.test_closing import end_now, sessions
from tests.log.test_checks import published
from tests.support.servers import API, run

__all__ = ["lot", "people", "sessions"]

pytestmark = pytest.mark.anyio

LOT = 3001


async def sold(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    """Three bids from Bidders 1, 2 and 3. Bidder 3 wins at $12,100 over $12,000, and the lot is
    public as lot 3001."""
    ines, priya, dana = (
        await people("Ines Okafor"),
        await people("Priya Raman"),
        await people("Dana Whitfield"),
    )
    await ines.accepted(lot, 11_000_00)
    await priya.accepted(lot, 12_000_00)
    await dana.accepted(lot, 13_000_00)
    await end_now(db, lot, timedelta(seconds=1))
    await closing.close_due(sessions)
    await published(db, lot)


async def saved(client: AsyncClient, lot: int) -> dict[str, Any]:
    response = await client.get(f"/api/auctions/{lot}/log/file")
    assert response.status_code == 200, response.text
    found: dict[str, Any] = json.loads(response.text)
    return found


def revealed(log: dict[str, Any]) -> list[dict[str, Any]]:
    entry = next(each for each in log["entries"] if each["kind"] == "revealed")
    bids: list[dict[str, Any]] = entry["data"]["bids"]
    return bids


async def trigger_refuses(db: AsyncSession, lot: int) -> None:
    """The log's trigger is on again: no change to an entry gets through."""
    with pytest.raises(DBAPIError, match="append-only"):
        await db.execute(
            text("UPDATE log_entries SET kind = kind WHERE auction_id = :lot"),
            {"lot": lot},
        )
    await db.rollback()


async def test_a_changed_maximum_fails_its_seal_and_the_file_holds_it(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    await sold(people, db, lot, sessions)
    before = await saved(client, lot)

    await tamper.change_maximum(db, LOT, bid=1, cents=460_00)

    after = await saved(client, lot)
    assert [each["maximum"] for each in revealed(after)] == [
        460_00,
        12_000_00,
        13_000_00,
    ]
    # Only the maximum changed: every fingerprint is as the app wrote it.
    assert [each["hash"] for each in after["entries"]] == [
        each["hash"] for each in before["entries"]
    ]
    failed = checks.check(after).failed
    assert "seals" in failed
    assert "chain" in failed
    assert "late" not in failed and "seller" not in failed
    await trigger_refuses(db, lot)


async def test_a_changed_winner_fails_only_the_rules(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    await sold(people, db, lot, sessions)
    before = await saved(client, lot)

    await tamper.change_winner(db, LOT, bidder=1)

    after = await saved(client, lot)
    assert (after["winner"], after["price"]) == (1, 12_100_00)
    assert after["entries"] == before["entries"]
    assert checks.check(after).failed == ["rules"]


async def test_a_removed_bid_breaks_the_chain_at_the_entry_after_it(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    await sold(people, db, lot, sessions)
    before = await saved(client, lot)
    gone = next(
        each
        for each in before["entries"]
        if each["kind"] == "bid" and each["data"]["bid"] == 2
    )

    await tamper.remove_bid(db, LOT, bid=2)

    after = await saved(client, lot)
    assert gone["seq"] not in [each["seq"] for each in after["entries"]]
    assert len(after["entries"]) == len(before["entries"]) - 1
    assert "chain" in checks.check(after).failed
    await trigger_refuses(db, lot)


async def test_two_changed_maximums_both_fail_their_seals(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    await sold(people, db, lot, sessions)

    await tamper.change_maximum(db, LOT, bid=1, cents=460_00)
    await tamper.change_maximum(db, LOT, bid=3, cents=470_00)

    after = await saved(client, lot)
    assert [each["maximum"] for each in revealed(after)] == [
        460_00,
        12_000_00,
        470_00,
    ]
    assert "seals" in checks.check(after).failed


async def test_bin_tamper_changes_one_bid_from_the_command_line(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    await sold(people, db, lot, sessions)

    done = run("bin/tamper", str(LOT), "maximum", "2", "460", env=dict(os.environ))

    assert done.returncode == 0, done.stderr
    assert "Lot 3001" in done.stdout and "bid 2" in done.stdout
    assert [each["maximum"] for each in revealed(await saved(client, lot))] == [
        11_000_00,
        460_00,
        13_000_00,
    ]
    await trigger_refuses(db, lot)


@pytest.mark.parametrize(
    "arguments",
    [
        ["9999", "maximum", "1", "460"],
        ["3001", "maximum", "7", "460"],
        ["3001", "remove", "7"],
        ["3001", "winner", "7"],
        ["3001", "maximum", "1", "lots"],
        ["3001", "repair"],
    ],
    ids=["no lot", "no bid", "no bid to remove", "no bidder", "no amount", "no change"],
)
async def test_bin_tamper_refuses_what_it_cannot_find_and_changes_nothing(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
    arguments: list[str],
) -> None:
    await sold(people, db, lot, sessions)
    before = await saved(client, lot)

    done = run("bin/tamper", *arguments, env=dict(os.environ))

    assert done.returncode != 0
    assert done.stderr.strip()
    after = await saved(client, lot)
    assert (after["entries"], after["winner"]) == (before["entries"], before["winner"])


async def test_a_live_lot_is_refused(
    people: People, db: AsyncSession, client: AsyncClient, lot: int
) -> None:
    await (await people("Priya Raman")).accepted(lot, 12_000_00)
    await published(db, lot)

    with pytest.raises(SystemExit, match="closed"):
        await tamper.change_maximum(db, LOT, bid=1, cents=460_00)
    await db.rollback()
    entries = await db.scalars(select(LogEntry).where(LogEntry.auction_id == lot))
    assert all("maximum" not in json.dumps(each.data) for each in entries)


def production() -> dict[str, str]:
    env = dict(os.environ)
    del env["APP_ENV"]
    return env


@pytest.mark.parametrize("app_env", [None, "production"], ids=["unset", "production"])
def test_bin_tamper_refuses_production_settings(app_env: str | None) -> None:
    env = production()
    if app_env:
        env["APP_ENV"] = app_env
    done = run("bin/tamper", "1254", "maximum", "6", "460", env=env)
    assert done.returncode != 0
    assert "only on a developer's computer" in done.stderr


def test_the_tamper_module_refuses_production_settings() -> None:
    done = subprocess.run(
        [sys.executable, "-m", "local.tamper", "1254", "maximum", "6", "460"],
        cwd=API,
        env=production(),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert done.returncode != 0
    assert "only on a developer's computer" in done.stderr
