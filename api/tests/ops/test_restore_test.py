"""The monthly restore test: the newest dump restored into a temporary database, every closed
auction's log checked there, and the database dropped (REQ-16 AC7)."""

import logging
from datetime import timedelta

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, OpsRun
from app.jobs import Job
from app.ops import backup, restore_test
from app.ops import due as ops
from app.settings import get_settings
from local import tamper
from tests.auctions.test_bidding import People, people
from tests.log.test_checks import lot
from tests.log.test_tampered import LOT, sold
from tests.ops.conftest import PASSWORD, Sessions, add_run, alerts, stored
from tests.support.tasks import run_tasks

__all__ = ["lot", "people"]

pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("storage", "tools")]

DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)
OURS = {"sweep", "back_up", "test_restore"}


async def temporary_database_exists(db: AsyncSession) -> bool:
    name = restore_test.temporary_database(get_settings())
    found = await db.scalar(
        text("SELECT count(*) FROM pg_database WHERE datname = :name"), {"name": name}
    )
    return bool(found)


async def restore_tests(db: AsyncSession) -> list[OpsRun]:
    db.expire_all()
    found = await db.scalars(
        select(OpsRun)
        .where(OpsRun.kind == "restore_test")
        .order_by(OpsRun.started_at.desc(), OpsRun.id.desc())
    )
    return list(found)


async def closed_auctions(db: AsyncSession) -> list[int]:
    found = await db.scalars(
        select(Auction.id).where(Auction.status.in_(("sold", "unsold")))
    )
    return sorted(found)


async def test_a_good_dump_passes_every_auction_and_leaves_no_database(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sold(people, db, lot, sessions)
    assert await backup.back_up(db, get_settings())

    outcome = await restore_test.run(db, get_settings())

    assert outcome is not None
    assert outcome.passed
    assert outcome.checked == await closed_auctions(db) == [lot]
    assert outcome.failed == []
    run = (await restore_tests(db))[0]
    assert (run.result, run.finished_at is not None) == ("passed", True)
    assert not await temporary_database_exists(db)


async def test_a_dump_with_a_tampered_auction_fails_alerts_and_leaves_no_database(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    await sold(people, db, lot, sessions)
    await tamper.change_maximum(db, LOT, 1, 11_500_00)
    await db.commit()
    assert await backup.back_up(db, get_settings())

    outcome = await restore_test.run(db, get_settings())

    assert outcome is not None
    assert not outcome.passed
    assert outcome.failed == [lot]
    assert (await restore_tests(db))[0].result == "failed"
    assert len(alerts(caplog)) == 1
    assert all(PASSWORD not in record.getMessage() for record in alerts(caplog))
    assert not await temporary_database_exists(db)


async def test_a_cut_off_dump_fails_alerts_and_leaves_no_database(
    people: People,
    db: AsyncSession,
    lot: int,
    sessions: Sessions,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    await sold(people, db, lot, sessions)
    name = await backup.back_up(db, get_settings())
    assert name
    whole = stored(name).read_bytes()
    stored(name).write_bytes(whole[: len(whole) // 2])

    outcome = await restore_test.run(db, get_settings())

    assert outcome is not None
    assert not outcome.passed
    assert (await restore_tests(db))[0].result == "failed"
    assert len(alerts(caplog)) == 1
    formatter = logging.Formatter()
    assert all(PASSWORD not in formatter.format(r) for r in alerts(caplog))
    assert not await temporary_database_exists(db)


@pytest.mark.parametrize(
    ("ago", "expected"), [(30 * DAY - MINUTE, False), (30 * DAY + MINUTE, True)]
)
async def test_a_restore_test_is_due_once_the_last_passed_is_30_days_old(
    db: AsyncSession, ago: timedelta, expected: bool
) -> None:
    await add_run(db, "backup", MINUTE, stored_file="backups/new.dump")
    await add_run(db, "restore_test", ago)
    assert (Job("test_restore") in await ops.due(db)) is expected


async def test_no_restore_test_is_due_without_a_stored_backup(
    db: AsyncSession,
) -> None:
    await add_run(db, "backup", MINUTE, result="failed")
    assert Job("test_restore") not in await ops.due(db)


async def test_a_failed_restore_test_is_tried_again_the_next_day_not_each_minute(
    db: AsyncSession,
) -> None:
    await add_run(db, "backup", MINUTE, stored_file="backups/new.dump")
    await add_run(db, "restore_test", 40 * DAY)
    failed = await add_run(db, "restore_test", DAY - MINUTE, result="failed")
    assert Job("test_restore") not in await ops.due(db)
    await db.execute(
        OpsRun.__table__.update()
        .where(OpsRun.id == failed.id)
        .values(started_at=OpsRun.started_at - 2 * MINUTE)
    )
    await db.commit()
    assert Job("test_restore") in await ops.due(db)


async def test_the_sweep_runs_a_due_restore_test_once(
    people: People, db: AsyncSession, lot: int, sessions: Sessions
) -> None:
    await sold(people, db, lot, sessions)
    assert await backup.back_up(db, get_settings())

    def ours(done: list[tuple[str, dict[str, object], str]]) -> list[tuple[str, str]]:
        """The sale's emails are due too, and are another story's."""
        return sorted((task, status) for task, _, status in done if task in OURS)

    first = await run_tasks(sessions, sweep=True)
    assert ours(first) == [("sweep", "succeeded"), ("test_restore", "succeeded")]
    second = await run_tasks(sessions, sweep=True)
    assert ours(second) == [("sweep", "succeeded")]
    assert [run.result for run in await restore_tests(db)] == ["passed"]
    assert not await temporary_database_exists(db)


@pytest.mark.parametrize(
    ("ago", "expected"), [(35 * DAY - MINUTE, 0), (35 * DAY + MINUTE, 1)]
)
async def test_35_days_with_no_passed_restore_test_alerts_the_team_once(
    db: AsyncSession,
    sessions: Sessions,
    caplog: pytest.LogCaptureFixture,
    ago: timedelta,
    expected: int,
) -> None:
    caplog.set_level(logging.INFO)
    await add_run(db, "backup", MINUTE, stored_file="backups/new.dump")
    await add_run(db, "restore_test", ago)
    # Tried lately, so none is due now.
    await add_run(db, "restore_test", MINUTE, result="failed")

    for _ in range(3):
        async with sessions() as own:
            await ops.due(own)

    found = alerts(caplog)
    assert len(found) == expected
    assert all("restore" in record.getMessage() for record in found)
