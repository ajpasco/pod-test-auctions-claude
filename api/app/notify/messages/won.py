"""The winner's email at the close. Its subject is the auction (docs/mockup.html#m-won)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.bidding import dollars
from app.db.models import Auction, Listing, Notification, Order
from app.notify.email import Email, Kind
from app.notify.messages.outbid import when


async def _write(db: AsyncSession, notification: Notification) -> Email:
    order, listing = (
        await db.execute(
            select(Order, Listing)
            .join(Auction, Auction.id == Order.auction_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Order.auction_id == notification.subject_id)
        )
    ).one()
    price = dollars(order.final_price_cents)
    return Email(
        subject=f"You won {listing.title}",
        heading="You won",
        paragraphs=(
            (
                f"{listing.title} is yours for {price}. Pay by {when(order.pay_by_at)}."
                " Test mode: no real money moves."
            ),
        ),
        button=f"Pay {price}",
        # The order's page comes with STR-43.
        path=f"/lots/{listing.lot_number}",
    )


# Always sent (REQ-7 AC4).
KIND = Kind(_write)
