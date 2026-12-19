"""Runs background tasks in this process, with Procrastinate's in-memory queue."""

from procrastinate.testing import InMemoryConnector
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks
from app.jobs import Job


async def run_tasks(
    sessions: async_sessionmaker[AsyncSession], *jobs: Job, sweep: bool = False
) -> list[tuple[str, dict[str, object], str]]:
    """Starts the jobs, and the sweep if asked, then works until the queue is empty. Returns each
    job's task, arguments and status. The sweep can also start by itself, as it does each minute."""
    queue = InMemoryConnector()
    with tasks.app.replace_connector(queue) as app:
        async with app.open_async():
            for job in jobs:
                await tasks.start(job)
            if sweep:
                await tasks.sweep.defer_async(timestamp=0)
            await app.run_worker_async(
                wait=False,
                listen_notify=False,
                install_signal_handlers=False,
                additional_context={"sessions": sessions},
            )
    return [
        (job["task_name"], job["args"], job["status"]) for job in queue.jobs.values()
    ]
