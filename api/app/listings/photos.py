"""The photos of a listing (REQ-2)."""

import asyncio
import io
import secrets
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

import pillow_heif
from PIL import Image, ImageOps
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import scheduling
from app.auctions.errors import AuctionEnded, AuctionNotFound, ListingHasBid
from app.db.models import Listing, ListingPhoto
from app.jobs import Job
from app.listings import editing
from app.listings.errors import (
    DraftNotFound,
    PhotoNotFound,
    TooFewPhotos,
    TooManyPhotos,
)
from app.settings import Settings, get_settings
from app.storage import (
    FileMissing,
    delete_copy,
    delete_upload,
    read_upload,
    store_copy,
    upload_address,
)

pillow_heif.register_heif_opener()

MOST_PHOTOS = 8
MOST_BYTES = 10 * 1024 * 1024
WIDTHS = (400, 800, 1600)
# WebP cannot hold more pixels a side.
MOST_HEIGHT = 16_383

# A photo whose copies are made. Only these are shown to anyone but the seller.
READY = ListingPhoto.small_key.is_not(None)

ADDRESS_LASTS = timedelta(minutes=10)
# By then an upload begun at the address's last moment has ended or failed.
UPLOAD_ENDS = timedelta(minutes=20)


@dataclass(frozen=True)
class Copies:
    """The public addresses of a photo's copies."""

    small_url: str
    medium_url: str
    large_url: str


@dataclass(frozen=True)
class Photo:
    """A photo as its seller sees it."""

    id: int
    state: Literal["checking", "ready", "refused"]
    copies: Copies | None


def shown(row: ListingPhoto) -> Photo:
    if row.checked_at is None:
        return Photo(row.id, "checking", None)
    keys = (row.small_key, row.medium_key, row.large_key)
    if None in keys:
        return Photo(row.id, "refused", None)
    base = get_settings().r2_public_base_url.rstrip("/")
    return Photo(row.id, "ready", Copies(*(f"{base}/{key}" for key in keys)))


async def of_listing(db: AsyncSession, listing_id: int) -> list[Photo]:
    """A listing's photos, in order. The caller has checked who may see them."""
    rows = await db.scalars(
        select(ListingPhoto)
        .where(ListingPhoto.listing_id == listing_id)
        .order_by(ListingPhoto.position)
    )
    return [shown(row) for row in rows]


async def first_of(
    db: AsyncSession, listing_ids: Sequence[int]
) -> dict[int, Copies | None]:
    """The first ready photo of each of these published listings, by the listing's ID. A photo added
    since it was published can still be checking (BUG-93)."""
    rows = await db.scalars(
        select(ListingPhoto)
        .ext(distinct_on(ListingPhoto.listing_id))
        .where(ListingPhoto.listing_id.in_(listing_ids), READY)
        .order_by(ListingPhoto.listing_id, ListingPhoto.position)
    )
    return {row.listing_id: shown(row).copies for row in rows}


async def _own(
    db: AsyncSession, seller_id: int, listing_id: int, *, lock: bool = False
) -> Listing:
    """The seller's own draft or published listing. Raises DraftNotFound for any other. `lock` also
    holds a published listing's auction, and refuses one that has a bid or has ended."""
    listing = await editing.own(db, seller_id, listing_id, lock=lock)
    if listing is None:
        raise DraftNotFound
    if lock and listing.status == "published":
        await scheduling.hold(db, listing.id)
    return listing


async def read(db: AsyncSession, seller_id: int, listing_id: int) -> list[Photo]:
    """The photos of the seller's own draft or listing."""
    await _own(db, seller_id, listing_id)
    return await of_listing(db, listing_id)


async def add(
    db: AsyncSession, seller_id: int, listing_id: int, content_type: str
) -> tuple[Photo, str]:
    """Adds a photo after the others, and gives the address to send its file to. Raises
    TooManyPhotos when the listing is full."""
    await _own(db, seller_id, listing_id, lock=True)
    count, last = (
        await db.execute(
            select(func.count(), func.max(ListingPhoto.position)).where(
                ListingPhoto.listing_id == listing_id
            )
        )
    ).one()
    if count >= MOST_PHOTOS:
        raise TooManyPhotos
    row = ListingPhoto(
        listing_id=listing_id,
        position=(last or 0) + 1,
        # The copies of a draft are private only because nobody can guess their address.
        upload_key=f"uploads/{secrets.token_urlsafe(24)}",
    )
    db.add(row)
    await db.commit()
    address = await asyncio.to_thread(
        upload_address, get_settings(), row.upload_key, content_type, ADDRESS_LASTS
    )
    return shown(row), address


async def finish(
    db: AsyncSession, seller_id: int, listing_id: int, photo_id: int
) -> tuple[Photo, Job | None]:
    """The photo whose file has been sent, and its check unless that is done. Raises PhotoNotFound."""
    await _own(db, seller_id, listing_id)
    row = await db.scalar(
        select(ListingPhoto).where(
            ListingPhoto.id == photo_id, ListingPhoto.listing_id == listing_id
        )
    )
    if row is None:
        raise PhotoNotFound
    return shown(row), None if row.checked_at else _check_of(photo_id)


async def remove(
    db: AsyncSession, seller_id: int, listing_id: int, photo_id: int
) -> None:
    """Removes a photo and its files. Raises PhotoNotFound, and TooFewPhotos for the last ready
    photo of a published listing, which is never without one."""
    # Locked, so a listing being published or edited never loses a photo that was counted.
    listing = await _own(db, seller_id, listing_id, lock=True)
    if listing.status == "published":
        others = select(ListingPhoto.id).where(
            ListingPhoto.listing_id == listing_id, ListingPhoto.id != photo_id, READY
        )
        mine = select(ListingPhoto.id).where(
            ListingPhoto.listing_id == listing_id, ListingPhoto.id == photo_id
        )
        if await db.scalar(mine) is None:
            raise PhotoNotFound
        if await db.scalar(others.limit(1)) is None:
            raise TooFewPhotos
    key = await db.scalar(
        delete(ListingPhoto)
        .where(ListingPhoto.id == photo_id, ListingPhoto.listing_id == listing_id)
        .returning(ListingPhoto.upload_key)
    )
    if key is None:
        raise PhotoNotFound
    # Before the commit, so a photo whose files are still there can be removed again. A check that
    # is running waits for the commit, then finds the photo gone and deletes the copies it made.
    await asyncio.to_thread(_delete_files, get_settings(), key)
    await db.commit()


def _check_of(photo_id: int) -> Job:
    return Job("check_photo", {"photo_id": photo_id})


async def unchecked(db: AsyncSession) -> list[Job]:
    """A check for each photo still waiting for one."""
    waiting = await db.scalars(
        select(ListingPhoto.id).where(ListingPhoto.checked_at.is_(None))
    )
    return [_check_of(photo_id) for photo_id in waiting]


async def check(db: AsyncSession, photo_id: int) -> None:
    """Checks an uploaded photo's real type and size, and makes its resized copies. Deletes a file
    that is not allowed. A published listing's photo joins it only while its auction may change:
    the check holds the auction before making the copies and again before saving them, and when
    the hold refuses, after the first bid or once it has ended, deletes the photo's row and files
    (REQ-2 AC2, BUG-129)."""
    row = await db.get(ListingPhoto, photo_id)
    if row is None or row.checked_at:
        return
    key, listing_id = row.upload_key, row.listing_id
    if not await _may_join(db, listing_id):
        await _refuse(db, photo_id, key)
        return
    # Nothing is held in the database during the slow part.
    await db.rollback()
    try:
        made = await asyncio.to_thread(_make_copies, get_settings(), key)
    except FileMissing:
        await _drop_if_abandoned(db, photo_id)
        return
    # Held until the commit, so no bid comes in before the photo is saved.
    if not await _may_join(db, listing_id):
        await _refuse(db, photo_id, key)
        return
    small, medium, large = _copy_keys(key) if made else (None, None, None)
    await db.execute(
        update(ListingPhoto)
        .where(ListingPhoto.id == photo_id, ListingPhoto.checked_at.is_(None))
        .values(
            checked_at=func.clock_timestamp(),
            small_key=small,
            medium_key=medium,
            large_key=large,
        )
    )
    await db.commit()
    if await db.scalar(select(ListingPhoto.id).filter_by(id=photo_id)) is None:
        await asyncio.to_thread(_delete_files, get_settings(), key)


async def _may_join(db: AsyncSession, listing_id: int) -> bool:
    """Whether a photo may still join the listing. A published listing's auction is held until
    the caller commits or rolls back, as `add` holds it."""
    status = await db.scalar(select(Listing.status).where(Listing.id == listing_id))
    if status != "published":
        return True
    try:
        await scheduling.hold(db, listing_id)
    except ListingHasBid, AuctionEnded, AuctionNotFound:
        return False
    return True


async def _refuse(db: AsyncSession, photo_id: int, upload_key: str) -> None:
    """Deletes a photo that may not join its listing, and then its files."""
    await db.execute(delete(ListingPhoto).where(ListingPhoto.id == photo_id))
    await db.commit()
    await asyncio.to_thread(_delete_files, get_settings(), upload_key)


async def _drop_if_abandoned(db: AsyncSession, photo_id: int) -> None:
    """Forgets a photo whose file never came, once it no longer can."""
    await db.execute(
        delete(ListingPhoto).where(
            ListingPhoto.id == photo_id,
            ListingPhoto.checked_at.is_(None),
            ListingPhoto.created_at < func.clock_timestamp() - UPLOAD_ENDS,
        )
    )
    await db.commit()


def _copy_keys(upload_key: str) -> list[str]:
    """Always the same for one upload, so a second check writes the same files."""
    name = upload_key.removeprefix("uploads/")
    return [f"photos/{name}/{width}.webp" for width in WIDTHS]


def _delete_files(settings: Settings, upload_key: str) -> None:
    delete_upload(settings, upload_key)
    for key in _copy_keys(upload_key):
        delete_copy(settings, key)


def _make_copies(settings: Settings, upload_key: str) -> bool:
    """Stores the copies of an upload. If the file is not allowed, deletes it and returns False."""
    file = read_upload(settings, upload_key, MOST_BYTES + 1)
    copies = _resized(file) if len(file) <= MOST_BYTES else None
    if copies is None:
        delete_upload(settings, upload_key)
        return False
    for key, copy in zip(_copy_keys(upload_key), copies, strict=True):
        store_copy(settings, key, copy)
    return True


def _resized(file: bytes) -> Sequence[bytes] | None:
    """The WebP copies of a photo, upright and with nothing the camera wrote. None when it is not a
    whole JPEG, PNG or HEIC. A photo is never enlarged."""
    try:
        with Image.open(io.BytesIO(file), formats=["JPEG", "PNG", "HEIF"]) as opened:
            photo = ImageOps.exif_transpose(opened)
    # What Pillow raises for a broken file, and for one that would fill the memory.
    except OSError, SyntaxError, ValueError, Image.DecompressionBombError:
        return None
    # The colour profile keeps a phone's colours true. It only fits the colours it was made for.
    profile = photo.info.get("icc_profile") if photo.mode in ("RGB", "RGBA") else None
    photo = photo.convert("RGBA" if photo.has_transparency_data else "RGB")
    # In place, so the smaller copies need no second one of a photo that fills hundreds of megabytes.
    photo.thumbnail((WIDTHS[-1], MOST_HEIGHT))
    copies = []
    for width in WIDTHS:
        copy = photo.copy()
        copy.thumbnail((width, MOST_HEIGHT))
        output = io.BytesIO()
        copy.save(output, "WEBP", quality=82, icc_profile=profile)
        copies.append(output.getvalue())
    return copies
