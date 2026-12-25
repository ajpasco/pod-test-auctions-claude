"""What an account shows about itself, and what everyone can see of it (REQ-15 AC1, REQ-9 AC2)."""

from dataclasses import dataclass

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.errors import AccountNotFound
from app.db.models import Auction, Listing, Order, Rating, User
from app.listings import photos

# The profile shows this many of the latest comments (REQ-9 AC2).
COMMENTS_SHOWN = 20


def received_as_seller(account_id: int) -> tuple[ColumnElement[bool], ...]:
    """The ratings a profile shows and counts: those the account received as a seller and no admin
    removed (REQ-9 AC2, REQ-15 AC1, BUG-248). Use with `as_seller`."""
    return (
        Rating.rated_id == account_id,
        Order.seller_id == account_id,
        Rating.removed_by_id.is_(None),
    )


def as_seller[*Ts](query: Select[*Ts]) -> Select[*Ts]:
    """Joins each rating to its order, for `received_as_seller`."""
    return query.join(Order, Order.id == Rating.order_id)


@dataclass(frozen=True)
class OwnProfile:
    display_name: str


def own_profile(user: User) -> OwnProfile:
    """What the signed-in user sees of their own account."""
    return OwnProfile(display_name=user.display_name or "")


@dataclass(frozen=True)
class Comment:
    """A rating's comment, with its month and not its lot or writer, so it ties no name to a bidder
    number (REQ-9 AC2)."""

    stars: int
    comment: str
    month: str


@dataclass(frozen=True)
class ProfileListing:
    lot_number: int | None
    title: str | None
    photo: photos.Copies | None
    status: str
    price_cents: int
    bid_count: int


@dataclass(frozen=True)
class Profile:
    account_id: int
    display_name: str
    average_stars: float | None
    rating_count: int
    # None unless the viewer is an admin (REQ-8 AC4).
    unpaid_order_count: int | None
    comments: list[Comment]
    listings: list[ProfileListing]


async def public_profile(
    db: AsyncSession, account_id: int, with_unpaid_count: bool
) -> Profile:
    """What everyone can see of an account, and the count of orders it left unpaid when
    `with_unpaid_count`: only an admin sees that, as a count that rises 48 hours after a close
    would name that lot's winner (REQ-8 AC4). Only ratings received as a seller count, and a
    removed one counts nowhere. Raises AccountNotFound for an unknown or deleted account."""
    user = await db.get(User, account_id)
    if user is None or user.deleted_at is not None:
        raise AccountNotFound
    average, rating_count = (
        await db.execute(
            as_seller(
                select(func.avg(Rating.stars), func.count()).select_from(Rating)
            ).where(*received_as_seller(account_id))
        )
    ).one()
    unpaid = None
    if with_unpaid_count:
        unpaid = await db.scalar(
            select(func.count()).where(
                Order.buyer_id == account_id, Order.status == "unpaid"
            )
        )
    return Profile(
        account_id=user.id,
        display_name=user.display_name or "",
        average_stars=float(average) if average is not None else None,
        rating_count=rating_count,
        unpaid_order_count=(unpaid or 0) if with_unpaid_count else None,
        comments=await _latest_comments(db, account_id),
        listings=await _listings(db, account_id),
    )


async def _latest_comments(db: AsyncSession, account_id: int) -> list[Comment]:
    rows = await db.scalars(
        as_seller(select(Rating))
        .where(
            *received_as_seller(account_id),
            Rating.comment.is_not(None),
            Rating.comment != "",
        )
        .order_by(Rating.created_at.desc(), Rating.id.desc())
        .limit(COMMENTS_SHOWN)
    )
    return [
        Comment(
            stars=rating.stars,
            comment=rating.comment or "",
            month=rating.created_at.strftime("%Y-%m"),
        )
        for rating in rows
    ]


async def _listings(db: AsyncSession, seller_id: int) -> list[ProfileListing]:
    """The seller's published listings, newest first. A draft has no auction, so it is not one."""
    rows = (
        await db.execute(
            select(Listing, Auction)
            .join(Auction, Auction.listing_id == Listing.id)
            .where(Listing.seller_id == seller_id)
            .order_by(Listing.published_at.desc(), Listing.id.desc())
        )
    ).all()
    first_photos = await photos.first_of(db, [listing.id for listing, _ in rows])
    return [
        ProfileListing(
            lot_number=listing.lot_number,
            title=listing.title,
            photo=first_photos.get(listing.id),
            status=auction.status,
            price_cents=auction.current_price_cents,
            bid_count=auction.bid_count,
        )
        for listing, auction in rows
    ]
