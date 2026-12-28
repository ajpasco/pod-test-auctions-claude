"""The seller's email when a lot ends with no bids. Its subject is the auction
(docs/mockup.html#m-unsold)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Listing, Notification
from app.notify.email import Email, Kind
from app.notify.messages._notice import Notice


async def _write(db: AsyncSession, notification: Notification) -> Email:
    title = await db.scalar(
        select(Listing.title)
        .join(Auction, Auction.listing_id == Listing.id)
        .where(Auction.id == notification.subject_id)
    )
    return Email(
        subject=f"{title} didn’t sell",
        heading="No bids this time",
        paragraphs=(f"{title} ended with no bids.",),
        button="See my listings",
        path="/my-listings",
    )


KIND = Kind(_write, turn_off="Turn off unsold emails")
NOTICE = Notice("auction", lambda title, _seller: f"{title} didn’t sell.")
