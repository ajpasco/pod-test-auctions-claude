"""Backups. The worker makes one once the newest is 24 hours old, and `bin/backup` runs this module
for one now. The latest 30 are kept."""

import asyncio
import logging
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from psycopg.conninfo import conninfo_to_dict
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import make_engine, make_sessions
from app.db.models import OpsRun
from app.settings import StorageSettings, inherited_environment, load
from app.storage import StorageError, delete_upload, store_file

# The names pg_dump reads a connection from. Given this way, the password is in no command line.
_PG_NAMES = {
    "host": "PGHOST",
    "port": "PGPORT",
    "user": "PGUSER",
    "password": "PGPASSWORD",
    "dbname": "PGDATABASE",
    "sslmode": "PGSSLMODE",
    "sslrootcert": "PGSSLROOTCERT",
    "channel_binding": "PGCHANNELBINDING",
    "options": "PGOPTIONS",
}

KEEP = 30
DUE_AFTER = timedelta(hours=24)
# A run with no result after this long has stopped with its worker, and another may start.
STOPPED_AFTER = timedelta(hours=1)
# The advisory lock that lets one worker at a time decide to start a backup.
_ONE_AT_A_TIME = 5201

log = logging.getLogger(__name__)


class BackupFailed(Exception):
    """The dump was not made or not stored."""


async def is_due(db: AsyncSession) -> bool:
    """No backup passed in the last 24 hours, and none is running."""
    recent = select(OpsRun.id).where(
        OpsRun.kind == "backup",
        or_(
            and_(OpsRun.result == "passed", OpsRun.started_at > func.now() - DUE_AFTER),
            and_(
                OpsRun.result.is_(None),
                OpsRun.started_at > func.now() - STOPPED_AFTER,
            ),
        ),
    )
    return not await db.scalar(select(recent.exists()))


async def back_up(
    db: AsyncSession, settings: StorageSettings, *, only_if_due: bool = False
) -> str | None:
    """Stores a dump of the database in the private bucket and returns its name there. With
    `only_if_due`, does nothing and returns None unless a backup is due."""
    await db.execute(select(func.pg_advisory_xact_lock(_ONE_AT_A_TIME)))
    if only_if_due and not await is_due(db):
        await db.rollback()
        return None
    run = OpsRun(kind="backup", started_at=func.clock_timestamp())
    db.add(run)
    # Committing lets go of the lock. Another worker then sees this run and starts none.
    await db.commit()

    name = f"backups/{datetime.now(UTC):%Y-%m-%dT%H-%M-%SZ}.dump"
    try:
        with tempfile.TemporaryDirectory() as folder:
            dump = Path(folder, "lotline.dump")
            await _dump(settings.database_url.get_secret_value(), dump)
            await asyncio.to_thread(store_file, settings, name, dump)
    except BackupFailed, StorageError:
        run.finished_at, run.result = func.clock_timestamp(), "failed"
        await db.commit()
        raise
    run.finished_at, run.result = func.clock_timestamp(), "passed"
    run.stored_file = name
    await db.commit()
    await _keep_newest(db, settings)
    return name


async def back_up_when_due(db: AsyncSession, settings: StorageSettings) -> str | None:
    """The worker's backup. A failure is recorded, and the next sweep tries again. Only the first
    failure since the last backup that passed goes to Sentry, so a long outage is one report."""
    try:
        return await back_up(db, settings, only_if_due=True)
    except BackupFailed, StorageError:
        level = logging.ERROR if await _first_failure(db) else logging.WARNING
        log.log(level, "a backup failed, and the next sweep tries again", exc_info=True)
        return None


async def _first_failure(db: AsyncSession) -> bool:
    passed = (
        select(func.max(OpsRun.started_at))
        .where(OpsRun.kind == "backup", OpsRun.result == "passed")
        .scalar_subquery()
    )
    failures = await db.scalar(
        select(func.count()).where(
            OpsRun.kind == "backup",
            OpsRun.result == "failed",
            or_(passed.is_(None), OpsRun.started_at > passed),
        )
    )
    return failures == 1


async def _keep_newest(db: AsyncSession, settings: StorageSettings) -> None:
    """Deletes the files of the backups older than the newest 30. Each one's run is kept, with no
    file. One that cannot be deleted now is deleted after the next backup."""
    old = await db.scalars(
        select(OpsRun)
        .where(
            OpsRun.kind == "backup",
            OpsRun.result == "passed",
            OpsRun.stored_file.is_not(None),
        )
        .order_by(OpsRun.started_at.desc(), OpsRun.id.desc())
        .offset(KEEP)
    )
    for run, key in [(run, run.stored_file) for run in old if run.stored_file]:
        try:
            await asyncio.to_thread(delete_upload, settings, key)
        except StorageError:
            log.exception("an old backup could not be deleted")
            return
        run.stored_file = None
        await db.commit()


def pg_environment(database_url: str) -> dict[str, str]:
    """The environment that connects pg_dump or pg_restore to the database."""
    parts = conninfo_to_dict(database_url)
    if unknown := parts.keys() - _PG_NAMES.keys():
        raise BackupFailed(
            f"DATABASE_URL has options pg_dump is not given: {sorted(unknown)}"
        )
    connection = {_PG_NAMES[part]: str(value) for part, value in parts.items()}
    return {**inherited_environment(), **connection}


async def _dump(database_url: str, target: Path) -> None:
    env = pg_environment(database_url)
    with target.open("wb") as output:
        try:
            process = await asyncio.create_subprocess_exec(
                *("pg_dump", "--format=custom", "--no-owner", "--no-privileges"),
                env=env,
                stdout=output,
            )
        except FileNotFoundError as error:
            raise BackupFailed("pg_dump is not installed on this computer") from error
        if await process.wait() != 0:
            raise BackupFailed("pg_dump failed")


async def main() -> str | None:
    settings = load(StorageSettings)
    engine = make_engine(settings.database_url.get_secret_value())
    try:
        async with make_sessions(engine)() as db:
            return await back_up(db, settings)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    try:
        print(asyncio.run(main()))
    except (BackupFailed, StorageError) as error:
        raise SystemExit(f"The backup failed: {error}") from None
