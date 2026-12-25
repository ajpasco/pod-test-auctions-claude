"""bin/verify-all, bin/live-check's log check and bin/log-inventory (REQ-16 AC11, REQ-19 AC6). A
stand-in API serves the shared logs, as a deployment's public addresses would."""

import json
import os
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import LogEntry
from tests.auctions.test_bidding import People, people
from tests.auctions.test_closing import sessions
from tests.log.test_checks import lot
from tests.log.test_tampered import sold
from tests.support.repository import ROOT
from tests.support.servers import Recorder, run

__all__ = ["lot", "people", "sessions"]

VECTORS = ROOT / "tests" / "vectors"
CLOSED = "/api/lots?show=closed&sort=ending_soon&page={}"


def shared(path: str) -> dict[str, Any]:
    found: dict[str, Any] = json.loads((VECTORS / f"{path}.json").read_text("utf-8"))[
        "log"
    ]
    return found


def hosts(api: Recorder, web: Recorder | None = None) -> dict[str, str]:
    return {
        **{name: os.environ[name] for name in ("PATH", "HOME")},
        "APP_ENV": "local",
        "API_HOST": api.address,
        "APP_HOST": (web or api).address,
    }


def card(auction: int, lot: int, status: str, ends_at: str) -> dict[str, Any]:
    return {
        "auction_id": auction,
        "lot_number": lot,
        "status": status,
        "ends_at": ends_at,
    }


def serve(
    api: Recorder, pages: list[list[tuple[dict[str, Any], dict[str, Any]]]]
) -> None:
    """Serves the closed view page by page, and each lot's saved log."""
    for number, lots in enumerate(pages, start=1):
        page = {"lots": [each for each, _ in lots], "page": number, "pages": len(pages)}
        api.answers[CLOSED.format(number)] = (200, json.dumps(page))
        for each, log in lots:
            path = f"/api/auctions/{each['auction_id']}/log/file"
            api.answers[path] = (200, json.dumps(log))


@pytest.fixture
def web() -> Any:
    with Recorder() as server:
        yield server


GOOD = [
    [
        (card(1, 1254, "sold", "2026-12-19T21:00:00Z"), shared("auctions/technics")),
        (card(2, 1249, "unsold", "2026-12-19T22:00:00Z"), shared("auctions/no-bids")),
    ],
    [
        (
            card(3, 1254, "cancelled", "2026-12-18T21:00:00Z"),
            shared("sealed/cancelled"),
        ),
        (
            card(4, 1255, "sold", "2026-12-20T21:00:00Z"),
            shared("auctions/extensions-ties-raise"),
        ),
    ],
]


def test_verify_all_passes_each_closed_auction_on_every_page(
    recorder: Recorder,
) -> None:
    serve(recorder, GOOD)
    done = run("bin/verify-all", env=hosts(recorder))
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines() == [
        "Pass: lot 1254 (sold)",
        "Pass: lot 1249 (unsold)",
        "Pass: lot 1254 (cancelled)",
        "Pass: lot 1255 (sold)",
    ]


@pytest.mark.parametrize(
    "spoiled", ["auctions/bad-changed", "auctions/bad-lot", "auctions/bad-salt"]
)
def test_verify_all_fails_naming_the_tampered_auction(
    recorder: Recorder, spoiled: str
) -> None:
    pages = [list(page) for page in GOOD]
    pages[1][1] = (pages[1][1][0], shared(spoiled))
    serve(recorder, pages)
    done = run("bin/verify-all", env=hosts(recorder))
    assert done.returncode == 1
    assert "Pass: lot 1254 (sold)" in done.stdout
    assert "Pass: lot 1249 (unsold)" in done.stdout
    assert "Fail: lot 1255 (sold)" in done.stderr
    assert "Check failed at" in done.stderr
    assert "Traceback" not in done.stderr


@pytest.mark.parametrize(
    ("listed", "log", "named"),
    [
        # Listed as sold, the file says it never closed and has no entries (BUG-241).
        (
            card(4, 1255, "sold", "2026-12-20T21:00:00Z"),
            {
                **shared("auctions/extensions-ties-raise"),
                "status": "live",
                "entries": [],
            },
            "live",
        ),
        (
            card(4, 1255, "sold", "2026-12-20T21:00:00Z"),
            {
                **shared("auctions/extensions-ties-raise"),
                "status": "scheduled",
                "entries": [],
            },
            "scheduled",
        ),
        # A good unsold log, listed as sold.
        (
            card(4, 1249, "sold", "2026-12-20T21:00:00Z"),
            shared("auctions/no-bids"),
            "unsold",
        ),
        # A good sold log of another lot.
        (
            card(4, 1299, "sold", "2026-12-20T21:00:00Z"),
            shared("auctions/extensions-ties-raise"),
            "1255",
        ),
    ],
)
def test_verify_all_fails_when_a_file_differs_from_its_listed_lot(
    recorder: Recorder, listed: dict[str, Any], log: dict[str, Any], named: str
) -> None:
    pages = [list(page) for page in GOOD]
    pages[1][1] = (listed, log)
    serve(recorder, pages)
    done = run("bin/verify-all", env=hosts(recorder))
    assert done.returncode == 1
    lot, status = listed["lot_number"], listed["status"]
    assert f"Pass: lot {lot} ({status})" not in done.stdout
    assert "Pass: lot 1254 (sold)" in done.stdout
    assert f"Fail: lot {lot} ({status})" in done.stderr
    assert named in done.stderr
    assert "Traceback" not in done.stderr


def test_verify_all_with_none_closed_passes(recorder: Recorder) -> None:
    serve(recorder, [[]])
    done = run("bin/verify-all", env=hosts(recorder))
    assert done.returncode == 0, done.stderr
    assert "No auction has closed" in done.stdout


def test_verify_all_fails_when_the_api_gives_no_list(recorder: Recorder) -> None:
    done = run("bin/verify-all", env=hosts(recorder))
    assert done.returncode == 1
    assert "closed lots" in done.stderr


def test_live_check_fails_when_the_newest_closed_auction_is_tampered(
    recorder: Recorder, web: Recorder
) -> None:
    pages = [list(page) for page in GOOD]
    pages[1][1] = (pages[1][1][0], shared("auctions/bad-changed"))
    serve(recorder, pages)
    done = run("bin/live-check", env=hosts(recorder, web))
    assert done.returncode == 1
    assert "Fail: lot 1255 (sold)" in done.stderr
    # Only the newest: the others are not fetched.
    fetched = {path for _, path, _ in recorder.requests if path.endswith("/log/file")}
    assert fetched == {"/api/auctions/4/log/file"}


def test_live_check_checks_only_the_newest_closed_auction(
    recorder: Recorder, web: Recorder
) -> None:
    pages = [list(page) for page in GOOD]
    pages[0][0] = (pages[0][0][0], shared("auctions/bad-changed"))
    serve(recorder, pages)
    done = run("bin/live-check", env=hosts(recorder, web))
    assert done.returncode == 0, done.stderr
    assert "Pass: lot 1255 (sold)" in done.stdout


def test_live_check_passes_with_none_closed(recorder: Recorder, web: Recorder) -> None:
    serve(recorder, [[(card(3, 1254, "cancelled", "2026-12-18T21:00:00Z"), {})]])
    done = run("bin/live-check", env=hosts(recorder, web))
    assert done.returncode == 0, done.stderr
    assert "No auction has closed, so there is no bid log to verify." in done.stdout


@pytest.mark.anyio
async def test_log_inventory_prints_three_counts_and_nothing_personal(
    people: People,
    db: AsyncSession,
    client: AsyncClient,
    lot: int,
    sessions: async_sessionmaker[AsyncSession],
) -> None:
    await sold(people, db, lot, sessions)
    entries = await db.scalar(select(func.count()).select_from(LogEntry))
    env = {name: os.environ[name] for name in ("PATH", "HOME", "DATABASE_URL")}
    done = run("bin/log-inventory", env=env)
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines() == [
        f"Log entries: {entries}",
        "Closed auctions: 1",
        "Published fingerprints: 0",
    ]
    for personal in ("Ines", "Priya", "Dana", "Theo", "@", "lotline:"):
        assert personal not in done.stdout + done.stderr


def test_log_inventory_needs_a_database() -> None:
    env = {name: os.environ[name] for name in ("PATH", "HOME")}
    done = run("bin/log-inventory", env=env)
    assert done.returncode == 1
    assert "DATABASE_URL" in done.stderr
