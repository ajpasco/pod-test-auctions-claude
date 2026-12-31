"""How often something may happen, counted in the database so that every copy of the API agrees."""

from datetime import timedelta

from sqlalchemy import func, select, update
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

    At most `limit` requests pass in any `window`, however the windows fall (BUG-28). The key keeps
    the times of the requests that still count. A refused request is not counted. Every call runs
    the same statements, passed or not, so its time cannot show which. A key never holds an email
    or a name: hash one first.
    """
    # The row is there before it is locked, so two first requests cannot both pass.
    await db.execute(
        insert(RateLimit)
        .values(key=key, window_started_at=func.clock_timestamp(), count=0)
        .on_conflict_do_nothing(index_elements=["key"])
    )
    found = await db.execute(
        select(RateLimit.window_started_at, RateLimit.count, RateLimit.later_offsets)
        .where(RateLimit.key == key)
        .with_for_update()
    )
    oldest, counted, offsets = found.one()
    # Read once the lock is held, so it is later than every time already kept.
    now = (await db.execute(select(func.clock_timestamp()))).scalar_one()
    times = [oldest] * max(counted - len(offsets), 0)
    times += [oldest + offset for offset in offsets]
    kept = [at for at in times if at > now - window]
    passed = len(kept) < limit
    if passed:
        kept.append(now)
    first = kept[0] if kept else now
    await db.execute(
        update(RateLimit)
        .where(RateLimit.key == key)
        .values(
            window_started_at=first,
            count=len(kept),
            later_offsets=[at - first for at in kept[1:]],
        )
    )
    return passed
