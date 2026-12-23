"""The browse page's banner: the three live auctions with the most bids (REQ-6 AC7). No one picks
them by hand."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.listings.browse import Card, View, catalog

SHOWN = 3


@dataclass(frozen=True)
class Featured:
    # The database's clock, which countdowns follow.
    now: datetime
    lots: list[Card]


async def featured(db: AsyncSession, viewer_id: int | None = None) -> Featured:
    """The first of the live lots sorted by most bids, whose ties keep one order on every load,
    with the hearts of `viewer_id`."""
    page = await catalog(db, View(sort="most_bids"), viewer_id)
    return Featured(page.now, page.lots[:SHOWN])
