"""The worker's daily backup, the 30 it keeps and the alert when none is new (REQ-16 AC7)."""

import asyncio
import logging
import re
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import OpsRun
from app.jobs import Job
from app.ops import backup
from app.ops import due as ops
from app.settings import get_settings
from tests.ops.conftest import PASSWORD, Sessions, add_run, alerts, stored
from tests.support.servers import port
from tests.support.tasks import run_tasks

pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("storage", "tools")]

DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)


async def backups(db: AsyncSession) -> list[OpsRun]:
    """Every backup, newest first."""
    db.expire_all()
    found = await db.scalars(
        select(OpsRun)
        .where(OpsRun.kind == "backup")
        .order_by(OpsRun.started_at.desc(), OpsRun.id.desc())
    )
    return list(found)


async def restore_tested_lately(db: AsyncSession) -> None:
    """A passed restore test yesterday, so that only the backup is due."""
    await add_run(db, "restore_test", DAY)


@pytest.mark.parametrize(
    ("ago", "expected"), [(DAY - MINUTE, False), (DAY + MINUTE, True)]
)
async def test_a_backup_is_due_once_the_newest_is_24_hours_old(
    db: AsyncSession, ago: timedelta, expected: bool
) -> None:
    await restore_tested_lately(db)
    await add_run(db, "backup", ago, stored_file="backups/old.dump")
    assert (Job("back_up") in await ops.due(db)) is expected


async def test_the_sweep_writes_one_dump_and_records_it(
    db: AsyncSession, sessions: Sessions
) -> None:
    await restore_tested_lately(db)
    old = await add_run(db, "backup", DAY + MINUTE, stored_file="backups/old.dump")

    first = await run_tasks(sessions, sweep=True)
    assert sorted(task for task, _, _ in first) == ["back_up", "sweep"]
    assert {status for _, _, status in first} == {"succeeded"}
    # Run twice, as every task is: the second sweep finds nothing due.
    second = await run_tasks(sessions, sweep=True)
    assert [task for task, _, _ in second] == ["sweep"]

    newest, *rest = await backups(db)
    assert [run.id for run in rest] == [old.id]
    assert (newest.result, newest.finished_at is not None) == ("passed", True)
    assert newest.stored_file is not None
    assert stored(newest.stored_file).read_bytes().startswith(b"PGDMP")


async def test_a_31st_backup_deletes_the_oldest_and_no_other_file(
    db: AsyncSession,
) -> None:
    older = [
        await add_run(db, "backup", (n + 1) * DAY, stored_file=f"backups/old-{n}.dump")
        for n in range(backup.KEEP)
    ]
    for run in older:
        assert run.stored_file
        stored(run.stored_file).write_bytes(b"PGDMP old")
    photo = stored("uploads/a-photo.jpg")
    photo.write_bytes(b"a photo")

    name = await backup.back_up(db, get_settings())

    assert name is not None and stored(name).exists()
    oldest, kept = older[-1], older[:-1]
    assert not stored(f"backups/old-{backup.KEEP - 1}.dump").exists()
    assert all(stored(f"backups/old-{n}.dump").exists() for n in range(len(kept)))
    assert photo.exists()
    runs = await backups(db)
    assert len(runs) == backup.KEEP + 1
    assert len([run for run in runs if run.stored_file]) == backup.KEEP
    assert oldest.id not in [run.id for run in runs if run.stored_file]


async def test_storage_that_is_down_fails_the_run_keeps_the_old_dumps_and_is_tried_again(
    db: AsyncSession,
) -> None:
    await restore_tested_lately(db)
    older = [
        await add_run(db, "backup", (n + 1) * DAY, stored_file=f"backups/old-{n}.dump")
        for n in range(backup.KEEP)
    ]
    for run in older:
        assert run.stored_file
        stored(run.stored_file).write_bytes(b"PGDMP old")
    # Nothing answers on this port.
    down = get_settings().model_copy(
        update={"local_services_url": f"http://127.0.0.1:{port(9)}"}
    )

    with pytest.raises(backup.StorageError):
        await backup.back_up(db, down)

    newest, *rest = await backups(db)
    assert (newest.result, newest.stored_file) == ("failed", None)
    assert newest.finished_at is not None
    assert [run.stored_file for run in rest] == [run.stored_file for run in older]
    assert all(stored(f"backups/old-{n}.dump").exists() for n in range(backup.KEEP))
    assert Job("back_up") in await ops.due(db)


async def test_two_workers_sweeping_together_make_one_backup(
    db: AsyncSession, sessions: Sessions
) -> None:
    await add_run(db, "backup", DAY + MINUTE, stored_file="backups/old.dump")

    async def worker() -> str | None:
        async with sessions() as own:
            return await backup.back_up(own, get_settings(), only_if_due=True)

    names = await asyncio.gather(worker(), worker())
    assert len([name for name in names if name]) == 1
    assert len(await backups(db)) == 2


async def test_a_backup_still_running_is_not_started_again(
    db: AsyncSession,
) -> None:
    await restore_tested_lately(db)
    await add_run(db, "backup", DAY + MINUTE, stored_file="backups/old.dump")
    await add_run(db, "backup", MINUTE, result=None)
    assert Job("back_up") not in await ops.due(db)
    assert await backup.back_up(db, get_settings(), only_if_due=True) is None


@pytest.mark.parametrize(
    ("ago", "expected"),
    [(timedelta(hours=26) - MINUTE, 0), (timedelta(hours=26) + MINUTE, 1)],
)
async def test_26_hours_with_no_backup_alerts_the_team_once(
    db: AsyncSession,
    sessions: Sessions,
    caplog: pytest.LogCaptureFixture,
    ago: timedelta,
    expected: int,
) -> None:
    caplog.set_level(logging.INFO)
    await restore_tested_lately(db)
    await add_run(db, "backup", ago, stored_file="backups/old.dump")
    await add_run(db, "backup", MINUTE * 5, result="failed")

    for _ in range(3):
        async with sessions() as own:
            await ops.due(own)

    found = alerts(caplog)
    assert len(found) == expected
    assert all("backup" in record.getMessage() for record in found)


async def test_a_failed_backup_is_reported_once_until_one_passes(
    db: AsyncSession, sessions: Sessions, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    await restore_tested_lately(db)
    await add_run(db, "backup", DAY + MINUTE, stored_file="backups/old.dump")
    down = get_settings().model_copy(
        update={"local_services_url": f"http://127.0.0.1:{port(9)}"}
    )

    for _ in range(3):
        async with sessions() as own:
            assert await backup.back_up_when_due(own, down) is None

    assert len(alerts(caplog)) == 1
    assert [run.result for run in await backups(db)][:3] == ["failed"] * 3


async def test_no_dump_name_log_or_alert_holds_the_database_password(
    db: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    await restore_tested_lately(db)
    await add_run(db, "backup", timedelta(hours=27), stored_file="backups/old.dump")
    down = get_settings().model_copy(
        update={"local_services_url": f"http://127.0.0.1:{port(9)}"}
    )
    # A failed backup and the alert that none is new.
    await backup.back_up_when_due(db, down)
    await ops.due(db)
    assert len(alerts(caplog)) == 2

    name = await backup.back_up(db, get_settings())
    assert name is not None
    assert re.fullmatch(r"backups/\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ\.dump", name)

    formatter = logging.Formatter()
    lines = [
        formatter.format(record)
        for record in caplog.records
        if record.name.startswith("app.")
    ]
    assert lines
    assert all(PASSWORD not in line for line in lines)
