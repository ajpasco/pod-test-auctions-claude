"""How often something may happen, counted in the database so that every copy of the API agrees."""

from datetime import timedelta

from sqlalchemy import case, func, or_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import RateLimit


async def count(db: AsyncSession, key: str, limit: int, window: timedelta) -> bool:
    """Counts one request against a key, and returns False when it is over the limit.

    The count is committed at once, so it stands whatever the request does next: call this before
    any other write.
    """
    counted = await add(db, key, limit, window)
    await db.commit()
    return counted


async def add(db: AsyncSession, key: str, limit: int, window: timedelta) -> bool:
    """Like `count`, in the caller's own transaction.

    A window begins with a key's first request. The next begins with the first request after it
    ends. A key never holds an email or a name: hash one first.
    """
    now = func.clock_timestamp()
    ended = RateLimit.window_started_at <= now - window
    counted = await db.scalar(
        insert(RateLimit)
        .values(key=key, window_started_at=now, count=1)
        .on_conflict_do_update(
            index_elements=["key"],
            set_={
                "window_started_at": case(
                    (ended, now), else_=RateLimit.window_started_at
                ),
                "count": case((ended, 1), else_=RateLimit.count + 1),
            },
            where=or_(ended, RateLimit.count < limit),
        )
        .returning(RateLimit.count)
    )
    return counted is not None
