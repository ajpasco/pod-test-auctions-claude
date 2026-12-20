"""A seller's draft: a listing with gaps that only they can see (REQ-2 AC4)."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import scheduling
from app.auctions.clock import db_now
from app.db.models import LOT_NUMBERS, Auction, Listing, User
from app.listings import rules
from app.listings.errors import DraftNotFound, DraftNotReady

type Draft = Listing


@dataclass(frozen=True)
class Published:
    """A listing just after it was published."""

    lot_number: int | None
    title: str | None
    status: str
    starts_at: datetime


async def start(db: AsyncSession, seller_id: int) -> Draft:
    """The seller's draft. Makes one if they have none."""
    # Of two requests at once, the second waits here, then finds the first one's draft.
    await db.execute(
        select(User.id).where(User.id == seller_id).with_for_update(key_share=True)
    )
    draft = await db.scalar(
        select(Listing)
        .where(Listing.seller_id == seller_id, Listing.status == "draft")
        .order_by(Listing.id)
        .limit(1)
    )
    if draft is None:
        draft = Listing(seller_id=seller_id)
        db.add(draft)
    await db.commit()
    return draft


async def read(
    db: AsyncSession, seller_id: int, listing_id: int, *, lock: bool = False
) -> Draft:
    """The seller's own draft. Raises DraftNotFound for any other. `lock` keeps other changes to it
    waiting until the caller commits."""
    query = select(Listing).where(
        Listing.id == listing_id,
        Listing.seller_id == seller_id,
        Listing.status == "draft",
    )
    if lock:
        query = query.with_for_update(key_share=True)
    draft = await db.scalar(query)
    if draft is None:
        raise DraftNotFound
    return draft


async def save(
    db: AsyncSession, seller_id: int, listing_id: int, values: dict[str, object]
) -> Draft:
    """Replaces what the seller has filled in. A start outside the next 7 days is kept, so the seller
    sees it again, and `check` refuses it. Raises DraftNotFound or DraftNotReady."""
    if wrong := rules.unstorable(values):
        raise DraftNotReady(fields=wrong)
    draft = await read(db, seller_id, listing_id, lock=True)
    for name, value in values.items():
        setattr(draft, name, value)
    await db.commit()
    return draft


async def check(db: AsyncSession, draft: Draft, photo_states: Collection[str]) -> None:
    """Raises DraftNotReady, with each field's message, unless the draft could be published."""
    if found := await rules.problems(db, draft, photo_states):
        raise DraftNotReady(fields=found)


async def to_publish(db: AsyncSession, seller_id: int, listing_id: int) -> Listing:
    """The seller's own draft, or the listing it became if it is already published. Keeps other
    changes to it and its photos waiting until the caller commits. Raises DraftNotFound."""
    listing = await db.scalar(
        select(Listing)
        .where(Listing.id == listing_id, Listing.seller_id == seller_id)
        .with_for_update(key_share=True)
    )
    if listing is None:
        raise DraftNotFound
    return listing


async def publish(
    db: AsyncSession,
    listing: Listing,
    photo_states: Collection[str],
    lot_number: int | None = None,
) -> Published:
    """Makes a listing from `to_publish` public and gives it an auction, and commits. One already
    published stays as it is, so a second click gets the first one's answer. `lot_number` is for the
    sample data. Raises DraftNotReady."""
    if listing.status == "draft":
        await check(db, listing, photo_states)
        listing.lot_number = lot_number or await db.scalar(LOT_NUMBERS.next_value())
        listing.published_at = await db_now(db)
        listing.status = "published"
        auction = await scheduling.schedule(db, listing)
        await db.commit()
    else:
        auction = (
            await db.scalars(select(Auction).where(Auction.listing_id == listing.id))
        ).one()
    return Published(
        listing.lot_number, listing.title, auction.status, auction.starts_at
    )
