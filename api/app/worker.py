"""The worker: `python -m app.worker`. Shows that it is alive and runs the background tasks."""

import asyncio
import logging
import socket

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import observability
from app.db.engine import make_engine, make_sessions
from app.ops import health
from app.settings import get_settings

log = logging.getLogger(__name__)


async def keep_beating(sessions: async_sessionmaker[AsyncSession]) -> None:
    worker = socket.gethostname()
    while True:
        try:
            async with sessions() as db:
                await health.beat(db, worker)
        except Exception:
            # One failed beat must not end the worker.
            log.exception("a heartbeat failed")
        await asyncio.sleep(health.BEAT_SECONDS)


async def main() -> None:
    settings = get_settings()
    observability.start(settings)
    # Imported after Sentry starts and the settings are known to be complete.
    from app.tasks import app

    engine = make_engine(settings.database_url.get_secret_value())
    beating = asyncio.create_task(keep_beating(make_sessions(engine)))
    try:
        async with app.open_async():
            # Returns when the process is asked to stop and the running tasks have ended.
            await app.run_worker_async()
    finally:
        beating.cancel()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
