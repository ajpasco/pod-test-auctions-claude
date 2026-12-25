"""What the backup and restore tests share: the stand-in for R2, and pg_dump and pg_restore."""

import logging
import os
import stat
from collections.abc import AsyncIterator, Iterator
from datetime import timedelta
from pathlib import Path

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.engine import make_engine, make_sessions
from app.db.models import OpsRun
from app.settings import get_settings
from local import storage as stand_in
from tests.support.servers import port, running, status, wait_until

Sessions = async_sessionmaker[AsyncSession]

STORAGE = f"http://127.0.0.1:{port(2)}"
BUCKET = os.environ["R2_BUCKET"]
PASSWORD = str(conninfo_to_dict(os.environ["DATABASE_URL"])["password"])

# The computer running the tests may have no pg_dump or pg_restore 19, so the database's own are
# used. Each refuses to run unless the password came in its environment.
TOOLS = {
    "pg_dump": """#!/usr/bin/env bash
[[ $PGPASSWORD == lotline ]] || { echo "no password was passed" >&2; exit 1; }
exec docker compose exec -T -e PGPASSWORD db pg_dump \
    --username="$PGUSER" --dbname="$PGDATABASE" "$@"
""",
    "pg_restore": """#!/usr/bin/env bash
[[ $PGPASSWORD == lotline ]] || { echo "no password was passed" >&2; exit 1; }
exec docker compose exec -T -e PGPASSWORD db pg_restore --username="$PGUSER" "$@"
""",
}


@pytest.fixture(autouse=True)
def no_runs(empty_tables: None) -> None:
    """These tests start with no backup and no restore test, where the others start with both."""
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
        connection.execute("DELETE FROM ops_runs")


@pytest.fixture(scope="module")
def storage() -> Iterator[None]:
    """The stand-in for R2 that `bin/dev` runs too."""
    with running("local"):
        wait_until(lambda: status(f"{STORAGE}/healthz") == 200)
        yield


@pytest.fixture
def tools(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name, script in TOOLS.items():
        tool = tmp_path / name
        tool.write_text(script)
        tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")


@pytest.fixture
async def sessions() -> AsyncIterator[Sessions]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


def alerts(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    """The backup and restore lines at the error level so far, which are what reach Sentry and the
    team. Call `caplog.set_level(logging.INFO)` first."""
    return [
        record
        for record in caplog.records
        if record.name.startswith("app.ops") and record.levelno >= logging.ERROR
    ]


def stored(key: str) -> Path:
    """Where the stand-in keeps a file of the private bucket."""
    return stand_in.file_of(BUCKET, key)


async def add_run(
    db: AsyncSession,
    kind: str,
    ago: timedelta,
    result: str | None = "passed",
    stored_file: str | None = None,
) -> OpsRun:
    """A backup or restore test that started `ago` before now, by the database's clock."""
    run = OpsRun(
        kind=kind,
        started_at=func.now() - ago,
        finished_at=None if result is None else func.now() - ago,
        result=result,
        stored_file=stored_file,
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)
    return run
