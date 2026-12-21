"""A seller changing a published listing until its first bid (REQ-2 AC2)."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import scheduling
from app.auctions.clock import db_now
from app.db.models import Auction, Listing
from app.listings import rules
from app.listings.errors import ListingNotFound, ListingNotReady, TermsLocked

# What the seller can change at any time before the first bid.
FREE = ("title", "description", "category", "location")
# What locks once the listing is due to go Live.
TERMS = ("starting_price_cents", "length_days", "starts_at")


@dataclass(frozen=True)
class Editable:
    """A published listing as its seller edits it."""

    id: int
    lot_number: int | None
    status: str
    title: str | None
    description: str | None
    category: str | None
    location: str | None
    starting_price_cents: int | None
    length_days: int | None
    starts_at: datetime
    bid_count: int
    terms_locked: bool


@dataclass(frozen=True)
class Edit:
    """A listing and its auction, both locked until the edit commits."""

    listing: Listing
    auction: Auction
    terms_locked: bool


async def own(
    db: AsyncSession, seller_id: int, listing_id: int, *, lock: bool = False
) -> Listing | None:
    """The seller's own draft or published listing. `lock` keeps other changes to it waiting until
    the caller commits."""
    query = select(Listing).where(
        Listing.id == listing_id, Listing.seller_id == seller_id
    )
    if lock:
        query = query.with_for_update(key_share=True)
    found: Listing | None = await db.scalar(query)
    return found


async def read(db: AsyncSession, seller_id: int, listing_id: int) -> Editable:
    """The seller's own published listing. Raises ListingNotFound for a draft or another's."""
    found = (
        await db.execute(
            select(Listing, Auction)
            .join(Auction, Auction.listing_id == Listing.id)
            .where(
                Listing.id == listing_id,
                Listing.seller_id == seller_id,
                Listing.status == "published",
            )
        )
    ).one_or_none()
    if found is None:
        raise ListingNotFound
    listing, auction = found
    return _editable(
        listing, auction, scheduling.terms_locked(auction, await db_now(db))
    )


async def to_edit(db: AsyncSession, seller_id: int, listing_id: int) -> Edit:
    """The seller's published listing and its auction, locked. Raises ListingNotFound, and refuses a
    listing that has a bid or has ended."""
    listing = await own(db, seller_id, listing_id, lock=True)
    if listing is None or listing.status != "published":
        raise ListingNotFound
    auction, locked = await scheduling.hold(db, listing.id)
    return Edit(listing, auction, locked)


async def save(
    db: AsyncSession,
    edit: Edit,
    values: dict[str, object],
    photo_states: Collection[str],
) -> Editable:
    """Replaces the listing's fields with `values`, under the rules of a new listing, and commits.
    Once its terms are locked, they must come back as they are. `photo_states` is each state its
    photos are in, read after `to_edit`. Raises ListingNotReady or TermsLocked."""
    listing, auction, locked = edit.listing, edit.auction, edit.terms_locked
    if wrong := rules.unstorable(values):
        raise ListingNotReady(fields=wrong)
    if locked and _changes_terms(listing, auction, values):
        raise TermsLocked
    for name in FREE if locked else FREE + TERMS:
        setattr(listing, name, values[name])
    found = await rules.problems(db, listing, photo_states)
    if locked:
        # The start has passed, and it cannot change.
        found.pop("starts_at", None)
    if found:
        raise ListingNotReady(fields=found)
    if not locked:
        await scheduling.schedule(db, listing, auction)
    now = await db_now(db)
    await db.commit()
    return _editable(listing, auction, scheduling.terms_locked(auction, now))


def _changes_terms(
    listing: Listing, auction: Auction, values: dict[str, object]
) -> bool:
    """Whether the price, length or start differs from the listing's. The start the seller set and
    the one the auction opened at both count as the same."""
    return (
        values["starting_price_cents"] != listing.starting_price_cents
        or values["length_days"] != listing.length_days
        or values["starts_at"] not in (listing.starts_at, auction.starts_at)
    )


def _editable(listing: Listing, auction: Auction, locked: bool) -> Editable:
    return Editable(
        id=listing.id,
        lot_number=listing.lot_number,
        status=auction.status,
        title=listing.title,
        description=listing.description,
        category=listing.category,
        location=listing.location,
        starting_price_cents=listing.starting_price_cents,
        length_days=listing.length_days,
        starts_at=auction.starts_at,
        bid_count=auction.bid_count,
        terms_locked=locked,
    )
