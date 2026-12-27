"""`bin/backup` waits until the dump is in the private bucket, then names it."""

import os
import shutil
import stat
from pathlib import Path

import pytest
from psycopg.conninfo import conninfo_to_dict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import OpsRun
from tests.support.servers import Recorder, run

pytestmark = pytest.mark.anyio

# The computer running the tests may have no pg_dump 19, so the database's own is used.
PG_DUMP = """#!/usr/bin/env bash
[[ $PGPASSWORD == lotline ]] || { echo "no password was passed" >&2; exit 1; }
exec docker compose exec -T -e PGPASSWORD db pg_dump \
    --username="$PGUSER" --dbname="$PGDATABASE" "$@"
"""


def backup_env(recorder: Recorder, tmp_path: Path) -> dict[str, str]:
    """Only what `./release merge` is promised to need: the database and R2 settings."""
    tool = tmp_path / "pg_dump"
    tool.write_text(PG_DUMP)
    tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
    names = [
        *("DATABASE_URL", "R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY"),
        *("R2_BUCKET", "HOME"),
    ]
    return {
        **{name: os.environ[name] for name in names},
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "APP_ENV": "local",
        "LOCAL_SERVICES_URL": f"http://{recorder.address}",
    }


async def test_backup_stores_a_dump_and_names_it(
    db: AsyncSession, recorder: Recorder, tmp_path: Path
) -> None:
    done = run("bin/backup", env=backup_env(recorder, tmp_path))
    assert done.returncode == 0, done.stderr
    stored = done.stdout.strip()

    uploads = [
        (path, body) for method, path, body in recorder.requests if method == "PUT"
    ]
    assert len(uploads) == 1
    path, body = uploads[0]
    assert path.partition("?")[0] == f"/r2/{os.environ['R2_BUCKET']}/{stored}"
    assert body.startswith(b"PGDMP")

    backup = (await db.scalars(select(OpsRun))).one()
    assert (backup.kind, backup.result, backup.stored_file) == (
        "backup",
        "passed",
        stored,
    )
    assert backup.finished_at is not None


async def test_backup_fails_when_storage_refuses(
    db: AsyncSession, recorder: Recorder, tmp_path: Path
) -> None:
    class Refuse(dict[str, tuple[int, str]]):
        def get(self, key: str, default: object = None) -> tuple[int, str]:
            return (403, "")

    recorder.answers = Refuse()
    done = run("bin/backup", env=backup_env(recorder, tmp_path))
    assert done.returncode != 0
    assert os.environ["R2_SECRET_ACCESS_KEY"] not in done.stderr
    backup = (await db.scalars(select(OpsRun))).one()
    assert (backup.result, backup.stored_file) == ("failed", None)


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
async def test_backup_names_a_missing_setting(
    recorder: Recorder, tmp_path: Path
) -> None:
    env = backup_env(recorder, tmp_path)
    del env["R2_BUCKET"]
    done = run("bin/backup", env=env)
    assert done.returncode != 0
    assert "R2_BUCKET" in done.stderr


PG_DUMP_FAILS = """#!/usr/bin/env bash
echo "pg_dump: error: connection to server failed" >&2
exit 1
"""


@pytest.mark.parametrize("failure", ["storage refuses", "pg_dump fails"])
async def test_a_backup_not_stored_says_so_with_no_password(
    failure: str, db: AsyncSession, recorder: Recorder, tmp_path: Path
) -> None:
    """STR-59: `./release` stops before merging when `bin/backup` exits with an error."""

    class Refuse(dict[str, tuple[int, str]]):
        def get(self, key: str, default: object = None) -> tuple[int, str]:
            return (403, "")

    env = backup_env(recorder, tmp_path)
    if failure == "storage refuses":
        recorder.answers = Refuse()
    else:
        (tmp_path / "pg_dump").write_text(PG_DUMP_FAILS)
    done = run("bin/backup", env=env)

    assert done.returncode != 0
    assert done.stdout == ""
    assert "The backup failed" in done.stderr
    password = str(conninfo_to_dict(os.environ["DATABASE_URL"])["password"])
    for secret in (password, os.environ["R2_SECRET_ACCESS_KEY"]):
        assert secret not in done.stdout + done.stderr
    if failure == "pg_dump fails":
        assert [method for method, _, _ in recorder.requests if method == "PUT"] == []
    backup = (await db.scalars(select(OpsRun))).one()
    assert (backup.result, backup.stored_file) == ("failed", None)
