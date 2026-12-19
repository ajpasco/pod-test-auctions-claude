import os
import subprocess
import sys
import time
from datetime import timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import rate_limits
from app.db.models import RateLimit
from tests.support.servers import API

pytestmark = pytest.mark.anyio

MINUTE = timedelta(minutes=1)


async def test_requests_pass_up_to_the_limit(db: AsyncSession) -> None:
    passed = [await rate_limits.count(db, "bids:1", 3, MINUTE) for _ in range(5)]
    assert passed == [True, True, True, False, False]
    assert await rate_limits.count(db, "bids:2", 3, MINUTE)


async def test_requests_pass_again_once_the_window_ends(db: AsyncSession) -> None:
    for _ in range(4):
        await rate_limits.count(db, "bids:1", 3, MINUTE)
    row = (await db.scalars(select(RateLimit))).one()
    row.window_started_at = func.clock_timestamp() - MINUTE
    await db.commit()
    passed = [await rate_limits.count(db, "bids:1", 3, MINUTE) for _ in range(4)]
    assert passed == [True, True, True, False]


async def test_a_count_is_kept_when_the_request_then_fails(db: AsyncSession) -> None:
    assert await rate_limits.count(db, "bids:1", 1, MINUTE)
    await db.rollback()
    assert not await rate_limits.count(db, "bids:1", 1, MINUTE)


def test_two_processes_share_one_limit() -> None:
    start = str(time.time() + 3)
    command = ("-m", "tests.support.count_requests", "bids:1", "30", "20", start)
    both = [
        subprocess.Popen(
            [sys.executable, *command],
            cwd=API,
            env=dict(os.environ),
            stdout=subprocess.PIPE,
            text=True,
        )
        for _ in range(2)
    ]
    passed = [int(process.communicate(timeout=60)[0]) for process in both]
    assert sum(passed) == 20
