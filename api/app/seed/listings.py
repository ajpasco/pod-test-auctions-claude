"""Sample listings: the mockup's 12 live lots and a scheduled one."""

import asyncio
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.clock import db_now, sample_time
from app.db.models import Listing, ListingPhoto, User
from app.listings import drafts
from app.listings.photos import WIDTHS
from app.schemas.listings import Category
from app.settings import Settings, get_settings
from app.storage import store_missing_copies

# The mockup names no seller for most lots. Those are Theo's.
SELLER = "theo@example.com"
# The mockup's drawings, in the sizes the app makes of every photo.
PHOTOS = Path(__file__).with_name("photos")


@dataclass(frozen=True)
class Lot:
    number: int
    title: str
    category: Category
    location: str
    starting_price_cents: int
    length_days: int
    photos: tuple[str, ...]
    description: str
    seller: str = SELLER
    # How long after the data is loaded it ends, for a live lot.
    ends_in: timedelta | None = None
    # How long after that it starts, for a scheduled one.
    starts_in: timedelta | None = None


LOTS = (
    Lot(
        1304,
        "1971 Rolex Submariner 1680",
        "Watches",
        "Portland, OR",
        5_000_00,
        3,
        ("watch",),
        "Matte dial with even patina. Serviced in 2023, with the receipt.",
        ends_in=timedelta(minutes=12, seconds=30),
    ),
    Lot(
        1291,
        "Eames lounge chair and ottoman",
        "Design",
        "Chicago, IL",
        1_500_00,
        3,
        ("chair",),
        "Rosewood shells with the original black leather. One button replaced.",
        seller="maximiliana.f@example.com",
        ends_in=timedelta(minutes=48, seconds=5),
    ),
    Lot(
        1308,
        "1989 Porsche 911 Turbo",
        "Cars",
        "Scottsdale, AZ",
        10_000_00,
        5,
        ("car", "car-front-wheel", "car-rear-wheel", "car-cabin"),
        "G50 five-speed, matching numbers, Guards Red over black leather. 61,400 miles with"
        " service records from 1991.",
        seller="garage@example.com",
        ends_in=timedelta(hours=3, minutes=20),
    ),
    Lot(
        1268,
        "Leica M6 Classic",
        "Cameras",
        "Minneapolis, MN",
        2_425_00,
        3,
        ("camera",),
        "1986 body in black chrome. Meter tested, shutter serviced in 2024.",
        ends_in=timedelta(hours=5, minutes=41),
    ),
    Lot(
        1305,
        "1964 Gibson ES-335",
        "Music",
        "Nashville, TN",
        4_000_00,
        5,
        ("guitar",),
        "Cherry finish, all original but the tuners. Comes with its hard case.",
        ends_in=timedelta(hours=9, minutes=12),
    ),
    Lot(
        1306,
        "Hasselblad 500C/M",
        "Cameras",
        "Santa Fe, NM",
        1_200_00,
        3,
        ("camera",),
        "80 mm lens and two film backs. New light seals.",
        ends_in=timedelta(hours=14, minutes=55),
    ),
    Lot(
        1301,
        "1958 Hans Wegner Papa Bear chair and ottoman in the original wool",
        "Design",
        "Madison, WI",
        2_500_00,
        5,
        ("chair",),
        "Teak arms and the original grey wool, with light wear on one arm.",
        ends_in=timedelta(days=1, hours=2),
    ),
    Lot(
        1303,
        "Omega Speedmaster Professional",
        "Watches",
        "Houston, TX",
        2_000_00,
        5,
        ("watch",),
        "1969 case with the caliber 861. Keeps time within four seconds a day.",
        ends_in=timedelta(days=1, hours=9),
    ),
    Lot(
        1309,
        "Braun T3 pocket radio",
        "Music",
        "Brooklyn, NY",
        80_00,
        3,
        ("radio",),
        "Works on a 9 V battery. One hairline crack on the back.",
        ends_in=timedelta(days=2, hours=4),
    ),
    Lot(
        1307,
        "1974 Colnago Super road bike",
        "Other",
        "Asheville, NC",
        900_00,
        7,
        ("bike",),
        "57 cm frame in the original red. New tires and cables.",
        ends_in=timedelta(days=3, hours=1),
    ),
    Lot(
        1310,
        "Noguchi Akari floor lamp",
        "Design",
        "Los Angeles, CA",
        150_00,
        5,
        ("lamp",),
        "Washi paper shade on a steel base, rewired for a standard bulb.",
        ends_in=timedelta(days=4, hours=6),
    ),
    Lot(
        1302,
        "Signed abstract screen print, 1969",
        "Design",
        "Chicago, IL",
        250_00,
        7,
        ("print",),
        "Number 42 of 100, signed in pencil. Framed behind glass.",
        ends_in=timedelta(days=5, hours=20),
    ),
    Lot(
        1312,
        "1982 Masi Gran Criterium",
        "Other",
        "Boulder, CO",
        900_00,
        5,
        ("bike",),
        "56 cm frame, Campagnolo Super Record throughout.",
        starts_in=timedelta(days=1),
    ),
)


async def load(db: AsyncSession) -> None:
    """Publishes each lot as a seller would. A live one is published at a time in the past, so that
    it ends when the mockup says."""
    # Every time, because the stand-in for R2 keeps its files where the computer may clear them.
    await asyncio.to_thread(_store_photos, get_settings())
    numbers = [lot.number for lot in LOTS]
    loaded = set(
        await db.scalars(
            select(Listing.lot_number).where(Listing.lot_number.in_(numbers))
        )
    )
    for lot in LOTS:
        if lot.number not in loaded:
            await _publish(db, lot)


async def _publish(db: AsyncSession, lot: Lot) -> None:
    seller_id = (
        await db.scalars(select(User.id).where(func.lower(User.email) == lot.seller))
    ).one()
    now = await db_now(db)
    listing = Listing(
        seller_id=seller_id,
        title=lot.title,
        description=lot.description,
        category=lot.category,
        location=lot.location,
        starting_price_cents=lot.starting_price_cents,
        length_days=lot.length_days,
        starts_at=now + lot.starts_in if lot.starts_in else None,
    )
    db.add(listing)
    await db.flush()
    for position, name in enumerate(lot.photos, 1):
        small, medium, large = _keys(lot.number, position, name)
        db.add(
            ListingPhoto(
                listing_id=listing.id,
                position=position,
                upload_key=f"uploads/sample-{lot.number}-{position}",
                small_key=small,
                medium_key=medium,
                large_key=large,
                checked_at=now,
            )
        )
    if lot.ends_in is None:
        await drafts.publish(db, listing, {"ready"}, lot.number)
        return
    with sample_time(now + lot.ends_in - timedelta(days=lot.length_days)):
        await drafts.publish(db, listing, {"ready"}, lot.number)


def _keys(number: int, position: int, name: str) -> list[str]:
    # Named for the drawing too, because a file already stored under a key is never replaced.
    folder = f"photos/sample-{number}-{position}-{name}"
    return [f"{folder}/{width}.webp" for width in WIDTHS]


def _store_photos(settings: Settings) -> None:
    files = {
        key: PHOTOS / name / f"{width}.webp"
        for lot in LOTS
        for position, name in enumerate(lot.photos, 1)
        for width, key in zip(WIDTHS, _keys(lot.number, position, name), strict=True)
    }
    store_missing_copies(settings, files)
