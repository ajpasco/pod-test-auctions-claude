"""The public copy of each closed auction's log, on GitHub (REQ-10 AC7, STR-37). The tests run the
stand-in of `api/local/github.py`, which answers as GitHub's contents API does. Each test gets a
repository of its own there."""

import asyncio
import base64
import json
import logging
import os
import subprocess
import sys
from collections.abc import AsyncIterator, Iterator
from typing import Any
from uuid import uuid4

import httpx
import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.auctions import closing
from app.db.engine import make_engine, make_sessions
from app.db.models import AuctionBidder, PublishedFingerprint, User
from app.jobs import Job
from app.settings import get_settings
from tests.auctions.test_bidding import People, add_lot, lot, people
from tests.auctions.test_closing import end_now, publish, sale
from tests.support.servers import API, Recorder, port, running, status, wait_until
from tests.support.tasks import run_tasks

__all__ = ["lot", "people"]

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

REFUSED_TOKEN = "refused-made-up-github-token"


@pytest.fixture
async def sessions() -> AsyncIterator[Sessions]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


@pytest.fixture(scope="module")
def stand_in() -> Iterator[str]:
    """The stand-ins of `api/local/`, on a port of this worktree's own."""
    url = f"http://127.0.0.1:{port(6)}"
    with running("local", env={"LOCAL_SERVICES_URL": url}):
        wait_until(lambda: status(f"{url}/healthz") == 200)
        yield url


@pytest.fixture(autouse=True)
def repo(stand_in: str, monkeypatch: pytest.MonkeyPatch) -> str:
    """The app publishes to a new, empty repository on the stand-in."""
    name = f"example/fingerprints-{uuid4().hex[:12]}"
    monkeypatch.setattr(get_settings(), "local_services_url", stand_in)
    monkeypatch.setattr(get_settings(), "fingerprint_repo", name)
    return name


def commits(stand_in: str, repo: str) -> list[dict[str, Any]]:
    """Every commit in the repository, newest first, as GitHub lists them."""
    answer = httpx.get(f"{stand_in}/github/repos/{repo}/commits")
    assert answer.status_code == 200, answer.text
    found: list[dict[str, Any]] = answer.json()
    return found


def published_file(stand_in: str, repo: str, number: int) -> bytes | None:
    """The file as anyone can read it in the public repository, or None."""
    answer = httpx.get(
        f"{stand_in}/github/repos/{repo}/contents/lots/{number}.json",
        headers={"Accept": "application/vnd.github.raw+json"},
    )
    if answer.status_code == 404:
        return None
    assert answer.status_code == 200, answer.text
    return answer.content


async def closed_sale(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> int:
    """Theo's published lot, sold to Dana at $12,100. Returns its lot number."""
    await sale(people, lot)
    number = await publish(db, lot)
    await end_now(db, lot)
    await closing.close_due(sessions)
    return number


async def saved_log(client: AsyncClient, auction_id: int) -> dict[str, Any]:
    answer = await client.get(f"/api/auctions/{auction_id}/log/file")
    assert answer.status_code == 200, answer.text
    found: dict[str, Any] = answer.json()
    return found


def publishing(auction_id: int) -> Job:
    return Job("publish_log", {"auction_id": auction_id})


async def records(db: AsyncSession) -> list[PublishedFingerprint]:
    db.expire_all()
    await db.rollback()
    return list(await db.scalars(select(PublishedFingerprint)))


def errors(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    """Only a line at the error level goes to Sentry."""
    return [line for line in caplog.records if line.levelno >= logging.ERROR]


# It works


async def test_a_closed_auction_gets_one_commit_and_the_page_links_to_it(
    people: People,
    client: AsyncClient,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    stand_in: str,
    repo: str,
) -> None:
    number = await closed_sale(people, db, lot, sessions)
    before = await saved_log(client, lot)
    assert before["public_copy_url"] is None

    done = await run_tasks(sessions, publishing(lot))

    # The sweep also runs, as each minute, and sends the close's emails.
    assert [(task, status) for task, _, status in done if task == "publish_log"] == [
        ("publish_log", "succeeded")
    ]
    (commit,) = commits(stand_in, repo)
    file = published_file(stand_in, repo, number)
    assert file is not None
    copy = json.loads(file)
    final = before["entries"][-1]["hash"]
    assert copy["entries"][-1]["hash"] == final
    assert copy["entries"][-1]["kind"] == "closed"
    assert final in commit["commit"]["message"]

    (record,) = await records(db)
    assert (record.auction_id, record.fingerprint, record.commit_sha) == (
        lot,
        final,
        commit["sha"],
    )
    url = (await saved_log(client, lot))["public_copy_url"]
    assert url == f"{stand_in}/github/{repo}/blob/HEAD/lots/{number}.json"
    # The link opens the copy itself.
    assert (await asyncio.to_thread(httpx.get, url)).content == file


async def test_an_unsold_auction_is_published_too(
    client: AsyncClient,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    stand_in: str,
    repo: str,
) -> None:
    number = await publish(db, lot)
    await end_now(db, lot)
    await closing.close_due(sessions)

    await run_tasks(sessions, publishing(lot))

    assert len(commits(stand_in, repo)) == 1
    file = published_file(stand_in, repo, number)
    assert file is not None
    copy = json.loads(file)
    assert (copy["status"], copy["winner"], copy["price"]) == ("unsold", None, None)
    assert [entry["kind"] for entry in copy["entries"]] == ["opened", "closed"]
    assert (await saved_log(client, lot))["public_copy_url"] is not None


async def test_the_file_matches_save_log_and_names_nobody(
    people: People,
    client: AsyncClient,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    stand_in: str,
    repo: str,
) -> None:
    number = await closed_sale(people, db, lot, sessions)
    await run_tasks(sessions, publishing(lot))
    file = published_file(stand_in, repo, number)
    assert file is not None
    copy = json.loads(file)
    saved = await saved_log(client, lot)

    # The same file as Save log, apart from when each was saved.
    assert {**copy, "saved_at": None} == {**saved, "saved_at": None}
    # Written as the browser's Save log writes it.
    assert file.decode() == json.dumps(copy, indent=2, ensure_ascii=False) + "\n"
    assert (copy["start"], copy["price"], copy["winner"]) == (10_000_00, 12_100_00, 2)
    bids = [entry for entry in copy["entries"] if entry["kind"] == "bid"]
    assert len(bids) == 2
    for entry in bids:
        assert entry["code"] == f"{entry['data']['bid']}-{entry['hash'][:12]}"

    text = file.decode()
    users = list(await db.scalars(select(User)))
    assert len(users) == 3
    for user in users:
        assert user.display_name and user.email
        assert user.display_name not in text
        assert user.email not in text
    # Bidder numbers only: no field could hold an account.
    assert not _keys(copy) & {
        "user_id",
        "account_id",
        "seller_id",
        "buyer_id",
        "email",
        "name",
    }
    assert {row.bidder_number for row in await db.scalars(select(AuctionBidder))} >= {
        1,
        2,
    }


def _keys(value: object) -> set[str]:
    """Every key at any depth."""
    if isinstance(value, dict):
        return set(value) | {key for item in value.values() for key in _keys(item)}
    if isinstance(value, list):
        return {key for item in value for key in _keys(item)}
    return set()


# Edges


async def test_running_it_twice_makes_one_commit(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    stand_in: str,
    repo: str,
) -> None:
    await closed_sale(people, db, lot, sessions)
    await run_tasks(sessions, publishing(lot))
    await run_tasks(sessions, publishing(lot))
    assert len(commits(stand_in, repo)) == 1
    assert len(await records(db)) == 1


async def test_a_crash_after_the_commit_makes_no_second_commit_and_saves_the_record(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    stand_in: str,
    repo: str,
) -> None:
    await closed_sale(people, db, lot, sessions)
    await run_tasks(sessions, publishing(lot))
    (commit,) = commits(stand_in, repo)
    # As if the worker stopped after GitHub took the commit and before the record was saved.
    await db.execute(delete(PublishedFingerprint))
    await db.commit()

    done = await run_tasks(sessions, publishing(lot))

    assert {status for _, _, status in done} == {"succeeded"}
    assert len(commits(stand_in, repo)) == 1
    (record,) = await records(db)
    assert record.commit_sha == commit["sha"]


async def test_the_sweep_publishes_closed_auctions_and_leaves_live_ones(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    stand_in: str,
    repo: str,
) -> None:
    await closed_sale(people, db, lot, sessions)
    live = await add_lot(db, (await people("Theo Lind")).user_id)
    await publish(db, live)

    done = await run_tasks(sessions, sweep=True)

    assert ("publish_log", {"auction_id": lot}, "succeeded") in done
    assert all(args != {"auction_id": live} for _, args, _ in done)
    assert len(commits(stand_in, repo)) == 1
    assert [record.auction_id for record in await records(db)] == [lot]


# Failures


async def test_while_github_is_down_it_is_not_published_and_the_sweep_publishes_it_later(
    people: People,
    client: AsyncClient,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    stand_in: str,
    repo: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await closed_sale(people, db, lot, sessions)
    with monkeypatch.context() as down:
        down.setattr(get_settings(), "local_services_url", "http://127.0.0.1:1")
        await run_tasks(sessions, publishing(lot))
    assert await records(db) == []
    # The result page says "Not published yet." while there is no address.
    assert (await saved_log(client, lot))["public_copy_url"] is None

    await run_tasks(sessions, sweep=True)

    assert len(commits(stand_in, repo)) == 1
    assert len(await records(db)) == 1
    assert (await saved_log(client, lot))["public_copy_url"] is not None


async def test_a_file_with_other_content_is_left_alone_with_one_alert(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    stand_in: str,
    repo: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    number = await closed_sale(people, db, lot, sessions)
    other = b'{"lot": 1, "entries": []}\n'
    answer = await asyncio.to_thread(
        httpx.put,
        f"{stand_in}/github/repos/{repo}/contents/lots/{number}.json",
        headers={"Authorization": "Bearer made-up-github"},
        json={"message": "Someone else's file", "content": _base64(other)},
    )
    assert answer.status_code == 201, answer.text
    caplog.clear()

    await run_tasks(sessions, publishing(lot))
    await run_tasks(sessions, publishing(lot))
    await run_tasks(sessions, sweep=True)

    assert published_file(stand_in, repo, number) == other
    assert len(commits(stand_in, repo)) == 1
    (alert,) = errors(caplog)
    assert getattr(alert, "fields", {}).get("auction_id") == lot


async def test_a_refused_token_raises_one_alert_with_no_token_in_the_log_or_event(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    stand_in: str,
    repo: str,
    recorder: Recorder,
) -> None:
    """In a process of its own with Sentry on, as the worker runs it."""
    await closed_sale(people, db, lot, sessions)
    done = await asyncio.to_thread(
        subprocess.run,
        [sys.executable, "-c", _WITH_SENTRY, str(lot)],
        cwd=API,
        env={
            **os.environ,
            "SENTRY_DSN_API": recorder.sentry_dsn,
            "LOCAL_SERVICES_URL": stand_in,
            "FINGERPRINT_REPO": repo,
            "FINGERPRINT_REPO_TOKEN": REFUSED_TOKEN,
        },
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    wait_until(lambda: len(recorder.sentry_events()) >= 1)

    assert len(recorder.sentry_events()) == 1
    assert commits(stand_in, repo) == []
    assert await records(db) == []
    reported = b"".join(body for _, _, body in recorder.requests).decode()
    for written in (done.stdout, done.stderr, reported):
        assert REFUSED_TOKEN not in written
    assert "refused" in reported.lower()


async def test_a_refused_token_in_this_process_logs_one_error_without_the_token(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    stand_in: str,
    repo: str,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await closed_sale(people, db, lot, sessions)
    monkeypatch.setattr(
        get_settings(), "fingerprint_repo_token", SecretStr(REFUSED_TOKEN)
    )
    caplog.clear()

    await run_tasks(sessions, publishing(lot))

    assert len(errors(caplog)) == 1
    formatter = logging.Formatter()
    for line in caplog.records:
        written = formatter.format(line) + repr(vars(line))
        assert REFUSED_TOKEN not in written
    assert commits(stand_in, repo) == []
    assert await records(db) == []


def _base64(content: bytes) -> str:
    return base64.b64encode(content).decode()


_WITH_SENTRY = """
import asyncio, sys
import sentry_sdk
from app import observability
from app.db.engine import make_engine, make_sessions
from app.jobs import Job
from app.settings import get_settings
from tests.support.tasks import run_tasks

async def main(auction_id):
    settings = get_settings()
    observability.start(settings)
    engine = make_engine(settings.database_url.get_secret_value())
    await run_tasks(make_sessions(engine), Job("publish_log", {"auction_id": auction_id}))
    await engine.dispose()
    sentry_sdk.flush()

asyncio.run(main(int(sys.argv[1])))
"""
