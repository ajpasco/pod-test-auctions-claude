"""The seller's email when the buyer did not pay within 48 hours. Its subject is the order
(docs/mockup.html#m-unpaid)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Listing, Notification, Order, User
from app.notify.email import Email, Kind
from app.notify.messages._notice import Notice


async def _write(db: AsyncSession, notification: Notification) -> Email:
    order, title, buyer = (
        await db.execute(
            select(Order, Listing.title, User.display_name)
            .join(Auction, Auction.id == Order.auction_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .join(User, User.id == Order.buyer_id)
            .where(Order.id == notification.subject_id)
        )
    ).one()
    return Email(
        subject=f"{title} wasn’t paid for",
        heading="The buyer didn’t pay",
        paragraphs=(
            (
                f"{buyer or 'Deleted user'} didn’t pay within 48 hours, so the order is"
                " closed. You can list the item again."
            ),
        ),
        button="View order",
        path=f"/orders/{order.id}",
    )


KIND = Kind(_write, turn_off="Turn off unpaid-order emails")
NOTICE = Notice("order", lambda title, _seller: f"{title} wasn’t paid for.")
