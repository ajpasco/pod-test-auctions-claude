"""Counts against one rate limit from a process of its own, and prints how many passed:
`python -m tests.support.count_requests <key> <tries> <limit> <start, in seconds since 1970>`."""

import asyncio
import sys
import time
from datetime import timedelta

from app.accounts import rate_limits
from app.db.engine import make_engine, make_sessions
from app.settings import get_settings


async def main(key: str, tries: int, limit: int, start: float) -> int:
    engine = make_engine(get_settings().database_url.get_secret_value())
    sessions = make_sessions(engine)

    async def ask() -> bool:
        async with sessions() as db:
            await asyncio.sleep(max(0.0, start - time.time()))
            return await rate_limits.count(db, key, limit, timedelta(minutes=1))

    passed = await asyncio.gather(*(ask() for _ in range(tries)))
    await engine.dispose()
    return sum(passed)


if __name__ == "__main__":
    key, tries, limit, start = sys.argv[1:]
    print(asyncio.run(main(key, int(tries), int(limit), float(start))))
