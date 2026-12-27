"""The seller's email at a sale. Its subject is the auction (docs/mockup.html#m-sold)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.bidding import dollars
from app.db.models import Auction, Listing, Notification, Order
from app.notify.email import Email, Kind
from app.notify.messages._notice import Notice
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
    sold = f"{listing.title} sold for {dollars(order.final_price_cents)}"
    return Email(
        subject=sold,
        heading="Your item sold",
        paragraphs=(
            (
                f"{sold}. The buyer has until {when(order.pay_by_at)} to pay. After the"
                f" {dollars(order.fee_cents)} fee, you’re owed"
                f" {dollars(order.seller_amount_cents)}."
            ),
        ),
        button="View order",
        path=f"/orders/{order.id}",
    )


# Always sent (REQ-7 AC4).
KIND = Kind(_write)
NOTICE = Notice("auction", lambda title, _seller: f"{title} sold.")
