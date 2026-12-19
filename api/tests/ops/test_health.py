import os
from datetime import timedelta

import psycopg
import pytest
from httpx import AsyncClient
from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import WorkerHeartbeat
from tests.support.servers import Link, Recorder, port, running, status, wait_until

pytestmark = pytest.mark.anyio


async def test_version_is_the_release_commit(client: AsyncClient) -> None:
    response = await client.get("/version")
    assert response.status_code == 200
    assert response.json() == {"commit": os.environ["RELEASE_COMMIT"]}


async def test_healthz_follows_the_database() -> None:
    url = os.environ["DATABASE_URL"]
    parts = psycopg.conninfo.conninfo_to_dict(url)
    link = Link((str(parts["host"]), int(str(parts["port"]))))
    link.mend()
    linked = url.replace(f":{parts['port']}/", f":{link.port}/")
    health = f"http://127.0.0.1:{port(3)}/healthz"

    with running(
        *("uvicorn", "app.main:app", "--port", str(port(3))),
        env={"DATABASE_URL": linked},
    ):
        wait_until(lambda: status(health) == 200)
        link.cut()
        assert status(health) == 503
        link.mend()
        wait_until(lambda: status(health) == 200)
        link.cut()


async def test_worker_health_needs_a_heartbeat(client: AsyncClient) -> None:
    assert (await client.get("/healthz/worker")).status_code == 503


@pytest.mark.parametrize(("age", "expected"), [(29, 200), (31, 503)])
async def test_worker_health_turns_at_30_seconds(
    age: int, expected: int, client: AsyncClient, db: AsyncSession
) -> None:
    db.add(
        WorkerHeartbeat(worker="one", last_seen_at=func.now() - timedelta(seconds=age))
    )
    await db.commit()
    assert (await client.get("/healthz/worker")).status_code == expected


async def test_a_worker_that_stops_is_reported_once(
    db: AsyncSession, recorder: Recorder
) -> None:
    health = f"http://127.0.0.1:{port(3)}/healthz/worker"
    env = {"SENTRY_DSN_API": recorder.sentry_dsn}

    async def stop_for_31_seconds() -> None:
        await db.execute(
            update(WorkerHeartbeat).values(
                last_seen_at=WorkerHeartbeat.last_seen_at - timedelta(seconds=31)
            )
        )
        await db.commit()

    with running("uvicorn", "app.main:app", "--port", str(port(3)), env=env):
        for outage in (1, 2):
            with running("app.worker"):
                wait_until(lambda: status(health) == 200)
            await stop_for_31_seconds()
            assert [status(health) for _ in range(3)] == [503, 503, 503]
            wait_until(
                lambda expected=outage: len(recorder.sentry_events()) == expected
            )
    assert len(recorder.sentry_events()) == 2
    assert "worker" in str(recorder.sentry_events()[0]["logentry"]).lower()
