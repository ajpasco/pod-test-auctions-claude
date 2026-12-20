"""The listings a seller published (REQ-2 AC6)."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Listing, Order
from app.listings import photos


@dataclass(frozen=True)
class MyListing:
    """A published listing as its seller sees it in the list."""

    id: int
    lot_number: int | None
    title: str | None
    photo: photos.Copies | None
    status: str
    price_cents: int
    bid_count: int
    starts_at: datetime
    ends_at: datetime
    can_change: bool
    order_id: int | None
    order_status: str | None


async def of_seller(db: AsyncSession, seller_id: int) -> list[MyListing]:
    """Every listing the seller published, newest first. A draft has no auction, so it is not one."""
    rows = (
        await db.execute(
            select(Listing, Auction, Order)
            .join(Auction, Auction.listing_id == Listing.id)
            .outerjoin(Order, Order.auction_id == Auction.id)
            .where(Listing.seller_id == seller_id)
            .order_by(Listing.published_at.desc(), Listing.id.desc())
        )
    ).all()
    first_photos = await photos.first_of(db, [listing.id for listing, _, _ in rows])
    return [
        MyListing(
            id=listing.id,
            lot_number=listing.lot_number,
            title=listing.title,
            photo=first_photos.get(listing.id),
            status=auction.status,
            price_cents=auction.current_price_cents,
            bid_count=auction.bid_count,
            starts_at=auction.starts_at,
            ends_at=auction.ends_at,
            can_change=_can_change(auction),
            order_id=order.id if order else None,
            order_status=order.status if order else None,
        )
        for listing, auction, order in rows
    ]


def _can_change(auction: Auction) -> bool:
    """Whether the seller may still edit or cancel it: until its first bid (REQ-2 AC2)."""
    return auction.status in ("scheduled", "live") and auction.bid_count == 0
