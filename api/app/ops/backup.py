"""Backups. `bin/backup` runs this module."""

import asyncio
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from psycopg.conninfo import conninfo_to_dict
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import make_engine, make_sessions
from app.db.models import OpsRun
from app.settings import StorageSettings, inherited_environment, load
from app.storage import StorageError, store_file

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


class BackupFailed(Exception):
    """The dump was not made or not stored."""


async def back_up(db: AsyncSession, settings: StorageSettings) -> str:
    """Stores a dump of the database in the private bucket and returns its name there."""
    run = OpsRun(kind="backup", started_at=func.clock_timestamp())
    db.add(run)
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
    return name


async def _dump(database_url: str, target: Path) -> None:
    parts = conninfo_to_dict(database_url)
    if unknown := parts.keys() - _PG_NAMES.keys():
        raise BackupFailed(
            f"DATABASE_URL has options pg_dump is not given: {sorted(unknown)}"
        )
    connection = {_PG_NAMES[part]: str(value) for part, value in parts.items()}
    with target.open("wb") as output:
        try:
            process = await asyncio.create_subprocess_exec(
                *("pg_dump", "--format=custom", "--no-owner", "--no-privileges"),
                env={**inherited_environment(), **connection},
                stdout=output,
            )
        except FileNotFoundError as error:
            raise BackupFailed("pg_dump is not installed on this computer") from error
        if await process.wait() != 0:
            raise BackupFailed("pg_dump failed")


async def main() -> str:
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
