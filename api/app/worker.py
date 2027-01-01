"""The worker: `python -m app.worker`. Shows that it is alive, opens and closes auctions on time and
runs the background tasks."""

import asyncio
import logging
import socket
import time
from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import observability
from app.auctions import closing, opening
from app.db.engine import make_engine, make_sessions
from app.log import seals
from app.ops import health
from app.settings import get_settings

log = logging.getLogger(__name__)

Sessions = async_sessionmaker[AsyncSession]
Step = Callable[[Sessions], Awaitable[None]]

LOOP_SECONDS = 0.25
# A step that keeps failing is reported to Sentry this often, not on every pass.
REPORT_SECONDS = 60


async def keep_beating(sessions: Sessions) -> None:
    worker = socket.gethostname()
    while True:
        try:
            async with sessions() as db:
                await health.beat(db, worker)
        except Exception:
            # One failed beat must not end the worker.
            log.exception("a heartbeat failed")
        await asyncio.sleep(health.BEAT_SECONDS)


async def keep_time(
    sessions: Sessions, steps: tuple[Step, ...] = (opening.open_due, closing.close_due)
) -> None:
    """Runs each step every 250 ms. It reads the database and not a schedule, so its first pass
    after a restart catches up."""
    reported: dict[Step, float] = {}
    while True:
        for step in steps:
            try:
                await step(sessions)
            except Exception:
                now = time.monotonic()
                first = now - reported.get(step, -REPORT_SECONDS) >= REPORT_SECONDS
                if first:
                    reported[step] = now
                # Only a line at the error level goes to Sentry.
                level = logging.ERROR if first else logging.WARNING
                log.log(level, "a step of the worker's loop failed", exc_info=True)
        await asyncio.sleep(LOOP_SECONDS)


async def main() -> None:
    settings = get_settings()
    observability.start(settings)
    # Imported after Sentry starts and the settings are known to be complete.
    from app.tasks import app

    engine = make_engine(settings.database_url.get_secret_value())
    sessions = make_sessions(engine)
    await seals.refuse_wrong_key(sessions, settings.seal_key)
    loops = [asyncio.create_task(loop(sessions)) for loop in (keep_beating, keep_time)]
    try:
        async with app.open_async():
            # Returns when the process is asked to stop and the running tasks have ended.
            await app.run_worker_async(additional_context={"sessions": sessions})
    finally:
        for loop in loops:
            loop.cancel()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
