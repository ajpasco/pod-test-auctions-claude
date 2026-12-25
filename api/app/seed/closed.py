"""Sample auctions that have closed: the mockup's Technics sale and its unsold lamp (REQ-10 AC12)."""

from datetime import timedelta
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import bidding, closing, scheduling
from app.auctions.clock import db_now, sample_time
from app.db.models import Auction, Listing, ListingPhoto, User
from app.seed import listings
from app.seed.listings import Lot

TECHNICS = Lot(
    1254,
    "Technics SL-1200 MK2",
    "Music",
    "Minneapolis, MN",
    400_00,
    5,
    # The drawings have no turntable, and the radio is the nearest.
    ("radio",),
    "Serviced in 2025 with a new stylus. Small scuff on the dust cover.",
    # A day ago, so its order has about a day left to pay when loaded, and it closed after the
    # lamp (BUG-236).
    ends_in=-timedelta(days=1),
)
# The live lot whose photo each one shows: the radio and the floor lamp.
SAME_DRAWING = {1254: 1309, 1249: 1310}
LAMP = Lot(
    1249,
    "Paper table lamp, 1970s",
    "Design",
    "Minneapolis, MN",
    45_00,
    3,
    ("lamp",),
    "Rice paper shade on a steel base. One small repair near the top ring.",
    ends_in=-timedelta(days=4),
)

# A bidder who only bid on the Technics, so that it had four.
INES = ("ines.okafor@example.com", "Ines Okafor")
# The Technics bids, by their bidders' email, in order. Bidders get their numbers by their first
# bid: Maximiliana 1, the garage 2, Ines 3 and Priya 4. Priya's $790 beats Ines's $770, and the
# $10 increment makes the price $780.
BIDS = (
    ("maximiliana.f@example.com", 400_00),
    ("garage@example.com", 450_00),
    ("maximiliana.f@example.com", 500_00),
    ("ines.okafor@example.com", 550_00),
    ("garage@example.com", 600_00),
    ("priya@example.com", 650_00),
    ("maximiliana.f@example.com", 700_00),
    ("ines.okafor@example.com", 770_00),
    ("priya@example.com", 790_00),
)


async def load(db: AsyncSession) -> None:
    """Publishes the two lots in the past, places the Technics bids at their times and closes both
    at their ends, as the worker would have."""
    loaded = set(
        await db.scalars(
            select(Listing.lot_number).where(
                Listing.lot_number.in_((TECHNICS.number, LAMP.number))
            )
        )
    )
    email, name = INES
    await db.execute(
        insert(User)
        .values(email=email, display_name=name, email_confirmed_at=func.now())
        .on_conflict_do_nothing()
    )
    for lot in (TECHNICS, LAMP):
        if lot.number in loaded:
            continue
        auction = await _publish(db, lot)
        if lot is TECHNICS:
            await _bid(db, auction)
        with sample_time(auction.ends_at):
            await closing.close(db, auction.id)


async def _publish(db: AsyncSession, lot: Lot) -> Auction:
    """Publishes the lot at the time that makes it end when `lot.ends_in` says. Unlike a seller's
    publishing, nothing is committed here: a worker that is running would otherwise close the lot,
    past its end, before its bids are in. Its photo is a live lot's copy of the same drawing, which
    `listings` has stored."""
    seller_id = (
        await db.scalars(select(User.id).where(func.lower(User.email) == lot.seller))
    ).one()
    ends_in = lot.ends_in or timedelta(0)
    starts_at = await db_now(db) + ends_in - timedelta(days=lot.length_days)
    listing = Listing(
        seller_id=seller_id,
        lot_number=lot.number,
        title=lot.title,
        description=lot.description,
        category=lot.category,
        location=lot.location,
        starting_price_cents=lot.starting_price_cents,
        length_days=lot.length_days,
        status="published",
        published_at=starts_at,
    )
    db.add(listing)
    await db.flush()
    (name,) = lot.photos
    small, medium, large = listings._keys(SAME_DRAWING[lot.number], 1, name)
    db.add(
        ListingPhoto(
            listing_id=listing.id,
            position=1,
            upload_key=f"uploads/sample-{lot.number}-1",
            small_key=small,
            medium_key=medium,
            large_key=large,
            checked_at=starts_at,
        )
    )
    with sample_time(starts_at):
        return await scheduling.schedule(db, listing)


async def _bid(db: AsyncSession, auction: Auction) -> None:
    """The bids, three hours apart, with the last one 48 minutes before the end."""
    users = {
        email: user_id
        for email, user_id in await db.execute(
            select(User.email, User.id).where(
                User.email.in_({email for email, _ in BIDS})
            )
        )
    }
    last = auction.ends_at - timedelta(minutes=48)
    for place, (email, maximum) in enumerate(BIDS):
        time = last - timedelta(hours=3) * (len(BIDS) - 1 - place)
        with sample_time(time):
            await bidding.place(db, auction.id, users[email], maximum, uuid4())
