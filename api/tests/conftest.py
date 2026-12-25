"""Shared fixtures. The tests use a real PostgreSQL and empty the app's tables before each test.

Run them with `checks/test`, or load `checks/env.sh` first.
"""

import os
from collections.abc import AsyncIterator, Iterator

import psycopg
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.support.servers import Recorder

if os.environ.get("APP_ENV") != "local":
    pytest.exit("The tests empty the database. Load checks/env.sh first.", returncode=1)

# A coding agent's session sets these, and Stripe's package then prints a hint to stderr among
# the JSON log lines. Production never has them, so the tests and the servers they start don't.
for name in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION"):
    os.environ.pop(name, None)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def empty_tables() -> None:
    from app.db.models import Base

    names = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
        connection.execute(f"TRUNCATE {names} RESTART IDENTITY CASCADE".encode())
        # Backed up and restore-tested just now, as a running app is, so that no test's sweep
        # starts either (STR-52). The tests in tests/ops/ empty ops_runs again.
        connection.execute(
            "INSERT INTO ops_runs (kind, started_at, finished_at, result, stored_file)"
            " VALUES ('backup', now(), now(), 'passed', 'backups/seed.dump'),"
            " ('restore_test', now(), now(), 'passed', 'backups/seed.dump')"
        )


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """Calls the app in this process, with its start-up and shut-down run."""
    from app.main import app

    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            yield client


@pytest.fixture
async def db() -> AsyncIterator[AsyncSession]:
    """A session of the test's own. Commit what the app should see."""
    from app.db.engine import make_engine, make_sessions
    from app.settings import get_settings

    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as session:
        yield session
    await engine.dispose()


@pytest.fixture
def recorder() -> Iterator[Recorder]:
    """A small web server that records what it is sent, in place of an outside service."""
    with Recorder() as server:
        yield server
