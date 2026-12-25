"""The monthly proof that a backup can be restored: the newest dump goes into a temporary database
on the same server, every closed auction's log is checked there as the verify page checks it, and
the database is dropped."""

import asyncio
import logging
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy import func, make_url, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, OpsRun
from app.log import checks, public_log
from app.log.errors import LogNotFound
from app.ops.backup import BackupFailed, pg_environment
from app.schemas.bid_logs import SavedLogOut
from app.settings import StorageSettings
from app.storage import StorageError, fetch_file

DUE_AFTER = timedelta(days=30)
# A test that failed, or stopped with its worker, is tried again after this long, with that day's
# backup. Not each minute: each failure alerts the team.
TRY_AGAIN_AFTER = timedelta(days=1)
CLOSED = ("sold", "unsold")
# The advisory lock that lets one worker at a time decide to start a test.
_ONE_AT_A_TIME = 5202

log = logging.getLogger(__name__)


class RestoreFailed(Exception):
    """pg_restore could not restore the dump."""


@dataclass(frozen=True)
class Outcome:
    """The closed auctions checked and the ones that failed, by ID. Not restored: none checked."""

    restored: bool = True
    checked: list[int] = field(default_factory=list)
    failed: list[int] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.restored and not self.failed


def temporary_database(settings: StorageSettings) -> str:
    name = make_url(settings.database_url.get_secret_value()).database
    return f"{name}_restore_test"


# The file of the newest backup that passed and is still stored.
_NEWEST_BACKUP = (
    select(OpsRun.stored_file)
    .where(
        OpsRun.kind == "backup",
        OpsRun.result == "passed",
        OpsRun.stored_file.is_not(None),
    )
    .order_by(OpsRun.started_at.desc(), OpsRun.id.desc())
    .limit(1)
)


async def is_due(db: AsyncSession) -> bool:
    """A backup is stored, none passed in 30 days and none was tried in the last day."""
    tests = select(OpsRun.id).where(OpsRun.kind == "restore_test")
    passed_lately = tests.where(
        OpsRun.result == "passed", OpsRun.started_at > func.now() - DUE_AFTER
    )
    tried_lately = tests.where(OpsRun.started_at > func.now() - TRY_AGAIN_AFTER)
    if await db.scalar(_NEWEST_BACKUP) is None:
        return False
    return not await db.scalar(select(passed_lately.exists() | tried_lately.exists()))


async def run(
    db: AsyncSession, settings: StorageSettings, *, only_if_due: bool = False
) -> Outcome | None:
    """Tests the newest backup and records the result. A failure alerts the team. None when no
    backup is stored or, with `only_if_due`, when no test is due."""
    await db.execute(select(func.pg_advisory_xact_lock(_ONE_AT_A_TIME)))
    key = await db.scalar(_NEWEST_BACKUP)
    if key is None or (only_if_due and not await is_due(db)):
        await db.rollback()
        return None
    test = OpsRun(kind="restore_test", started_at=func.clock_timestamp())
    db.add(test)
    # Committing lets go of the lock. Another worker then sees this test and starts none.
    await db.commit()

    try:
        outcome = await _restore_and_check(settings, key)
    except StorageError, BackupFailed, RestoreFailed, psycopg.Error, DBAPIError:
        log.exception("the restore test failed: the newest backup was not restored")
        outcome = Outcome(restored=False)
    else:
        if outcome.failed:
            log.error(
                "the restore test failed: closed auctions %s did not verify",
                outcome.failed,
            )
    test.finished_at = func.clock_timestamp()
    test.result = "passed" if outcome.passed else "failed"
    test.stored_file = key
    await db.commit()
    return outcome


async def _restore_and_check(settings: StorageSettings, key: str) -> Outcome:
    url = settings.database_url.get_secret_value()
    temporary = temporary_database(settings)
    with tempfile.TemporaryDirectory() as folder:
        dump = Path(folder, "lotline.dump")
        await asyncio.to_thread(fetch_file, settings, key, dump)
        # One left by a test that stopped half way goes first.
        await _drop(url, temporary)
        await _create(url, temporary)
        try:
            await _restore(url, temporary, dump)
            return await _check_every_closed_auction(url, temporary)
        finally:
            await _drop(url, temporary)


async def _create(url: str, name: str) -> None:
    async with await psycopg.AsyncConnection.connect(url, autocommit=True) as server:
        await server.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))


async def _drop(url: str, name: str) -> None:
    async with await psycopg.AsyncConnection.connect(url, autocommit=True) as server:
        await server.execute(
            sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(
                sql.Identifier(name)
            )
        )


async def _restore(url: str, name: str, dump: Path) -> None:
    env = {**pg_environment(url), "PGDATABASE": name}
    with dump.open("rb") as given:
        try:
            process = await asyncio.create_subprocess_exec(
                *("pg_restore", "--exit-on-error", "--single-transaction"),
                *("--no-owner", "--no-privileges", f"--dbname={name}"),
                env=env,
                stdin=given,
                # Its messages can quote the dump's rows, which hold email addresses.
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError as error:
            raise RestoreFailed(
                "pg_restore is not installed on this computer"
            ) from error
        if code := await process.wait():
            raise RestoreFailed(f"pg_restore failed with exit code {code}")


async def _check_every_closed_auction(url: str, name: str) -> Outcome:
    engine = make_engine(
        make_url(url).set(database=name).render_as_string(hide_password=False)
    )
    try:
        async with make_sessions(engine)() as db:
            closed = list(
                await db.scalars(
                    select(Auction.id)
                    .where(Auction.status.in_(CLOSED))
                    .order_by(Auction.id)
                )
            )
            failed = [each for each in closed if not await _verifies(db, each)]
    finally:
        await engine.dispose()
    return Outcome(checked=closed, failed=failed)


async def _verifies(db: AsyncSession, auction_id: int) -> bool:
    try:
        saved = await public_log.read_whole(db, auction_id)
    except LogNotFound:
        return False
    file = SavedLogOut.model_validate(saved, from_attributes=True)
    return checks.check(file.model_dump(mode="json")).passed
