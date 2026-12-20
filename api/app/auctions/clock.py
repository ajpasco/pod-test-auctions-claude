"""The database's clock, which decides every time in an auction (REQ-4 AC2)."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.settings import get_settings

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_sample_time: ContextVar[datetime | None] = ContextVar("sample_time", default=None)


async def db_now(db: AsyncSession) -> datetime:
    """The time now, to the whole millisecond: the log holds no smaller part, and an auction's row
    must agree with its log."""
    if sample := _sample_time.get():
        return sample
    now = func.date_trunc("milliseconds", func.clock_timestamp())
    time: datetime = (await db.execute(select(now))).scalar_one()
    return time


def in_ms(time: datetime) -> int:
    """A time as the log writes it: whole milliseconds since 1970."""
    return (time - _EPOCH) // timedelta(milliseconds=1)


@contextmanager
def sample_time(time: datetime) -> Iterator[None]:
    """Stops the clock at `time` for the code inside, so the sample data can have a past. Refused
    outside local mode."""
    get_settings().refuse_outside_local("The sample clock")
    before = _sample_time.set(time)
    try:
        yield
    finally:
        _sample_time.reset(before)
