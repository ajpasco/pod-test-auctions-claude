"""One order, as its buyer or its seller sees it (REQ-8 AC1, AC3, AC6, AC8)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db.models import Auction, Listing, Order, Rating, User
from app.listings import photos
from app.payments import account
from app.payments.errors import OrderNotFound


@dataclass(frozen=True)
class GivenRating:
    stars: int
    comment: str | None


@dataclass(frozen=True)
class OrderView:
    id: int
    role: Literal["buyer", "seller"]
    lot_number: int | None
    title: str | None
    photo: photos.Copies | None
    status: str
    final_price_cents: int
    pay_by_at: datetime
    paid_at: datetime | None
    rating: GivenRating | None
    seller_name: str
    buyer_name: str
    # Only the seller's answer carries these two. The buyer's schema has no place for them.
    fee_cents: int
    seller_amount_cents: int
    # Payments are stopped, so the buyer's order says why in place of Pay (REQ-8 AC10).
    payments_stopped: bool
    # The seller deleted their account, so the buyer's order offers no rating (BUG-254).
    seller_deleted: bool


async def read(db: AsyncSession, order_id: int, viewer: User) -> OrderView:
    """The order, for its buyer or its seller. Raises OrderNotFound for anyone else, admins too."""
    buyer, seller = aliased(User), aliased(User)
    found = (
        await db.execute(
            select(Order, Listing, buyer, seller)
            .join(Auction, Auction.id == Order.auction_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .join(buyer, buyer.id == Order.buyer_id)
            .join(seller, seller.id == Order.seller_id)
            .where(Order.id == order_id)
        )
    ).one_or_none()
    if found is None or viewer.id not in (found[0].buyer_id, found[0].seller_id):
        raise OrderNotFound
    order, listing, bought_by, sold_by = found
    given = await db.scalar(
        select(Rating).where(
            Rating.order_id == order.id,
            Rating.rater_id == viewer.id,
            Rating.removed_by_id.is_(None),
        )
    )
    first = await photos.first_of(db, [listing.id])
    return OrderView(
        id=order.id,
        role="buyer" if viewer.id == order.buyer_id else "seller",
        lot_number=listing.lot_number,
        title=listing.title,
        photo=first.get(listing.id),
        status=order.status,
        final_price_cents=order.final_price_cents,
        pay_by_at=order.pay_by_at,
        paid_at=order.paid_at,
        rating=GivenRating(given.stars, given.comment) if given else None,
        seller_name=sold_by.display_name or "Deleted user",
        buyer_name=bought_by.display_name or "Deleted user",
        fee_cents=order.fee_cents,
        seller_amount_cents=order.seller_amount_cents,
        payments_stopped=await account.stopped(db),
        seller_deleted=sold_by.deleted_at is not None,
    )
