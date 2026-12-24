"""100,000 made-up listings, to check the speed of search on this computer:
`python -m app.seed --load-test` (REQ-16 AC4). Running it again adds nothing.

They are written straight to the tables in one statement, because publishing each one would take
many minutes. So their auctions have no log entries and no bids: they are for timing searches and
pages, not for bidding. Their photos are the sample data's drawings, which `bin/sample-data` stores.
"""

import asyncio

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import make_engine, make_sessions
from app.db.models import Listing, User
from app.listings.photos import WIDTHS
from app.schemas.listings import Category
from app.seed.listings import LOTS, _keys
from app.settings import get_settings

COUNT = 100_000
# Far above the lot numbers that publishing gives, so the two never meet.
FIRST_NUMBER = 1_000_000
SELLER_EMAIL = "load-test@example.com"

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

# One statement: the listings, a photo for each, their auctions and each seller's number in it.
# One in ten is scheduled, one in ten has closed unsold and the rest are live, ending over a week.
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
        1000 + (n * 7919) % 5000000, 7, 'published', now()
    FROM generate_series(0, :count - 1) AS n
    JOIN kinds ON kinds.kind = n % :kinds
    RETURNING id, lot_number, category
),
photos AS (
    INSERT INTO listing_photos (
        listing_id, position, upload_key, small_key, medium_key, large_key, checked_at
    )
    SELECT made.id, 1, 'uploads/load-test-' || made.id,
        kinds.photo || '/' || :small || '.webp', kinds.photo || '/' || :medium || '.webp',
        kinds.photo || '/' || :large || '.webp', now()
    FROM made JOIN kinds ON kinds.kind = (made.lot_number - :first) % :kinds
),
auctions AS (
    INSERT INTO auctions (
        listing_id, status, starts_at, ends_at, current_price_cents, closed_at
    )
    SELECT made.id, timing.status, timing.ends_at - interval '7 days', timing.ends_at,
        1000 + ((made.lot_number - :first) * 7919) % 5000000,
        CASE WHEN timing.status = 'unsold' THEN timing.ends_at END
    FROM made, LATERAL (
        SELECT status, now() + make_interval(
                mins => CAST((made.lot_number - :first) % 10080 + 1 AS integer)
            )
            + CASE status
                WHEN 'scheduled' THEN interval '8 days'
                WHEN 'unsold' THEN interval '-8 days'
                ELSE interval '0'
            END AS ends_at
        FROM (
            SELECT CASE (made.lot_number - :first) % 10
                WHEN 0 THEN 'scheduled' WHEN 1 THEN 'unsold' ELSE 'live'
            END AS status
        ) AS chosen
    ) AS timing
    RETURNING id
)
INSERT INTO auction_bidders (auction_id, bidder_number, user_id)
SELECT id, 0, :seller FROM auctions
""")


async def load(db: AsyncSession) -> bool:
    """Adds the listings, and commits. False when they are already there."""
    if await db.scalar(select(Listing.id).where(Listing.lot_number == FIRST_NUMBER)):
        return False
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
    # Fresh statistics, so the planner knows the tables have grown.
    await db.execute(text("ANALYZE listings, listing_photos, auctions"))
    await db.commit()
    return True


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
