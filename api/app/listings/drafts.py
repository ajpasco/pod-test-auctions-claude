"""A seller's draft: a listing with gaps that only they can see (REQ-2 AC4)."""

from collections.abc import Collection

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Listing, User
from app.listings import rules
from app.listings.errors import DraftNotFound, DraftNotReady

type Draft = Listing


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
