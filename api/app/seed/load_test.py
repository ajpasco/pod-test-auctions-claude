"""100,000 made-up listings, to check the speed of search on this computer:
`python -m app.seed --load-test` (REQ-16 AC4). Running it again adds nothing.

The listings and their photos are written straight to the tables in one statement. Each auction
is made by `scheduling.schedule`, which opens it through `opening.open` and logs it, about 1,000
to a transaction, and one in ten is closed unsold by `closing.close` at its end (rule 5 of
`rules/fastapi.md`, BUG-107). Their times are set with the sample clock, so the live ones end
over the coming week. They have no bids: they are for timing searches and pages. Their photos are
the sample data's drawings, which `bin/sample-data` stores. A run that stopped part way is
finished by the next one.
"""

import asyncio
from datetime import datetime, timedelta

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import closing, scheduling
from app.auctions.clock import db_now, sample_time
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, User
from app.listings.photos import WIDTHS
from app.schemas.listings import Category
from app.seed.listings import LOTS, _keys
from app.settings import get_settings

COUNT = 100_000
# Far above the lot numbers that publishing gives, so the two never meet.
FIRST_NUMBER = 1_000_000
SELLER_EMAIL = "load-test@example.com"
# Auctions made in each transaction.
BATCH = 1_000
LENGTH_DAYS = 7

# Category, title and description. Each listing takes one of these, a place and its own number.
KINDS: tuple[tuple[Category, str, str], ...] = (
    ("Cameras", "Leica rangefinder camera", "Black paint body, shutter serviced."),
    ("Cameras", "Hasselblad medium format camera", "Waist level finder and one back."),
    ("Cameras", "Nikon film camera", "Meter works. Light wear on the top plate."),
    ("Watches", "Omega chronograph watch", "Steel case on its original bracelet."),
    ("Watches", "Seiko dive watch", "Bezel turns cleanly. New gaskets."),
    ("Design", "Teak lounge chair", "Restored frame with new cushions."),
    (
        "Design",
        "Walnut dining table and chairs",
        "Seats six. Small marks on one leaf.",
    ),
    ("Music", "Braun radio", "Plays on all bands. Battery cover present."),
    ("Music", "Tube amplifier", "Recapped in 2022. Quiet at idle."),
    ("Music", "Gibson electric guitar", "Original pickups and hard case."),
    ("Music", "Upright piano", "Tuned last spring. Buyer collects."),
    ("Design", "Paper floor lamp", "Shade without tears. Rewired."),
    ("Design", "Brass desk lamp", "Polished, with a new switch."),
    ("Other", "Steel road bicycle", "Campagnolo parts. Frame size 56."),
    ("Other", "Touring bicycle with racks", "Front and rear racks, new tires."),
    ("Design", "Signed screen print", "Framed behind glass. Edition of 50."),
    ("Design", "Oil painting of a harbor", "Canvas on stretcher, light craquelure."),
    ("Cars", "1970s sports car", "Runs and drives. Paperwork from new."),
    ("Other", "Vintage typewriter", "New ribbon. All keys strike."),
)
PLACES = (
    "Portland, OR",
    "Chicago, IL",
    "Austin, TX",
    "Denver, CO",
    "Boston, MA",
    "Minneapolis, MN",
    "Nashville, TN",
    "Santa Fe, NM",
    "Brooklyn, NY",
    "Asheville, NC",
    "Los Angeles, CA",
    "Seattle, WA",
)

# One statement: the listings and a photo for each.
_ADD = text("""
WITH kinds AS (
    SELECT ordinality - 1 AS kind, category, title, description, photo
    FROM unnest(
        CAST(:categories AS text[]), CAST(:titles AS text[]),
        CAST(:descriptions AS text[]), CAST(:photos AS text[])
    ) WITH ORDINALITY AS kinds (category, title, description, photo)
),
made AS (
    INSERT INTO listings (
        seller_id, lot_number, title, description, category, location,
        starting_price_cents, length_days, status, published_at
    )
    SELECT :seller, :first + n, kinds.title || ' no. ' || n, kinds.description,
        kinds.category, (CAST(:places AS text[]))[1 + (n / :kinds) % :place_count],
        1000 + (n * 7919) % 5000000, :length_days, 'published', now()
    FROM generate_series(0, :count - 1) AS n
    JOIN kinds ON kinds.kind = n % :kinds
    RETURNING id, lot_number
)
INSERT INTO listing_photos (
    listing_id, position, upload_key, small_key, medium_key, large_key, checked_at
)
SELECT made.id, 1, 'uploads/load-test-' || made.id,
    kinds.photo || '/' || :small || '.webp', kinds.photo || '/' || :medium || '.webp',
    kinds.photo || '/' || :large || '.webp', now()
FROM made JOIN kinds ON kinds.kind = (made.lot_number - :first) % :kinds
""")


def ends_at(lot_number: int, now: datetime) -> datetime:
    """The end of a lot's auction. One in ten closed unsold over a week ago, and the rest live,
    ending over the coming week."""
    n = lot_number - FIRST_NUMBER
    end = now + timedelta(minutes=n % 10080 + 1)
    return end - timedelta(days=8) if closes(lot_number) else end


def closes(lot_number: int) -> bool:
    return (lot_number - FIRST_NUMBER) % 10 == 1


async def load(db: AsyncSession) -> bool:
    """Adds the listings and their auctions, and commits. False when they are already there."""
    added = False
    if not await db.scalar(
        select(Listing.id).where(Listing.lot_number == FIRST_NUMBER)
    ):
        await _add_listings(db)
        added = True
    now = await db_now(db)
    while batch := list(
        await db.scalars(
            select(Listing)
            .outerjoin(Auction, Auction.listing_id == Listing.id)
            .where(Listing.lot_number >= FIRST_NUMBER, Auction.id.is_(None))
            .order_by(Listing.lot_number)
            .limit(BATCH)
            .with_for_update(of=Listing)
        )
    ):
        for listing in batch:
            if listing.lot_number is None:
                continue
            end = ends_at(listing.lot_number, now)
            with sample_time(end - timedelta(days=LENGTH_DAYS)):
                auction = await scheduling.schedule(db, listing)
            if closes(listing.lot_number):
                with sample_time(end):
                    # Its log's copy is published by the sweep.
                    await closing.close(db, auction.id)
        await db.commit()
        added = True
    if added:
        # Fresh statistics, so the planner knows the tables have grown.
        await db.execute(
            text("ANALYZE listings, listing_photos, auctions, log_entries")
        )
        await db.commit()
    return added


async def _add_listings(db: AsyncSession) -> None:
    seller = await db.scalar(select(User).where(func.lower(User.email) == SELLER_EMAIL))
    if seller is None:
        seller = User(
            email=SELLER_EMAIL,
            display_name="Load Test Seller",
            email_confirmed_at=func.now(),
        )
        db.add(seller)
        await db.flush()
    drawings = {lot.category: _keys(lot.number, 1, lot.photos[0]) for lot in LOTS}
    fallback = drawings["Cameras"]
    await db.execute(
        _ADD,
        {
            "seller": seller.id,
            "first": FIRST_NUMBER,
            "count": COUNT,
            "length_days": LENGTH_DAYS,
            "kinds": len(KINDS),
            "place_count": len(PLACES),
            "categories": [category for category, _, _ in KINDS],
            "titles": [title for _, title, _ in KINDS],
            "descriptions": [description for _, _, description in KINDS],
            # The folder of each kind's drawing.
            "photos": [
                drawings.get(category, fallback)[0].rsplit("/", 1)[0]
                for category, _, _ in KINDS
            ],
            "places": list(PLACES),
            "small": str(WIDTHS[0]),
            "medium": str(WIDTHS[1]),
            "large": str(WIDTHS[2]),
        },
    )
    await db.commit()


async def main() -> None:
    settings = get_settings()
    settings.refuse_outside_local("The load-test data")
    engine = make_engine(settings.database_url.get_secret_value())
    try:
        async with make_sessions(engine)() as db:
            added = await load(db)
    finally:
        await engine.dispose()
    print(
        f"{COUNT:,} load-test listings are added."
        if added
        else "The load-test listings are already there."
    )


if __name__ == "__main__":
    asyncio.run(main())
