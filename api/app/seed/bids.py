"""Sample bids on the live lots, up to the mockup's price and number of bids for each."""

from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import bidding
from app.auctions.clock import db_now, sample_time
from app.auctions.increments import increment
from app.db.models import Auction, Listing, User

# The sellers bid on each other's lots. Priya has no bids, so she can place her first.
BIDDERS = ("theo@example.com", "maximiliana.f@example.com", "garage@example.com")

# Each lot's number of bids, its price, and the leader's hidden maximum.
BIDS = {
    1304: (31, 14_200_00, 14_400_00),
    1291: (26, 4_650_00, 5_000_00),
    1308: (47, 128_500_00, 129_000_00),
    1268: (19, 2_875_00, 2_950_00),
    1305: (22, 8_925_00, 9_000_00),
    1306: (14, 2_150_00, 2_200_00),
    1301: (17, 6_300_00, 6_500_00),
    1303: (24, 5_225_00, 5_400_00),
    1309: (12, 290_00, 310_00),
    1307: (11, 1_925_00, 2_000_00),
    1310: (9, 385_00, 400_00),
    1302: (8, 620_00, 650_00),
}


async def load(db: AsyncSession) -> None:
    """Adds bids to each live lot that has none, as if placed since it opened. They go in by time
    across all the lots, because the limit on each account's bids counts them all."""
    now = await db_now(db)
    users = list(
        await db.scalars(
            select(User.id).where(User.email.in_(BIDDERS)).order_by(User.id)
        )
    )
    planned: list[tuple[datetime, int, int, int]] = []
    for lot_number, (count, price, hidden) in BIDS.items():
        found = await db.execute(
            select(Auction, Listing.seller_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(
                Listing.lot_number == lot_number,
                Auction.status == "live",
                Auction.bid_count == 0,
            )
        )
        for auction, seller_id in found:
            others = [user for user in users if user != seller_id]
            # With no bids, the price is still the starting price.
            maximums = _maximums(auction.current_price_cents, count, price, hidden)
            open_for = min(now, auction.ends_at) - auction.starts_at
            for place, maximum in enumerate(maximums):
                since = open_for * (place + 1) // (count + 1)
                # Whole milliseconds, as the real clock gives.
                since -= since % timedelta(milliseconds=1)
                bidder = others[place % len(others)]
                planned.append((auction.starts_at + since, auction.id, bidder, maximum))
    for time, auction_id, bidder, maximum in sorted(planned):
        with sample_time(time):
            await bidding.place(db, auction_id, bidder, maximum, uuid4())


def _maximums(start: int, count: int, price: int, hidden: int) -> list[int]:
    """Maximums that rise evenly from the starting price to one increment below the price, then the
    leader's."""
    step = increment(price)
    runner_up = price - step
    rising = [
        start + (runner_up - start) * place // (count - 2) // step * step
        for place in range(count - 1)
    ]
    return [*rising, hidden]
