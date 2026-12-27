"""A watched or bid-on lot has an hour or less left. Its subject is the auction
(docs/mockup.html#m-ending)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.bidding import dollars
from app.db.models import Auction, Listing, Notification
from app.notify.email import Email, Kind
from app.notify.messages._notice import Notice
from app.notify.messages.outbid import when


async def _write(db: AsyncSession, notification: Notification) -> Email:
    auction, listing = (
        await db.execute(
            select(Auction, Listing)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Auction.id == notification.subject_id)
        )
    ).one()
    return Email(
        subject=f"{listing.title} ends within 1 hour",
        heading="Ending soon",
        paragraphs=(
            (
                f"{listing.title} is at {dollars(auction.current_price_cents)} and ends"
                f" {when(auction.ends_at)}. A late bid can extend it."
            ),
        ),
        button="View lot",
        path=f"/lots/{listing.lot_number}",
    )


KIND = Kind(_write, turn_off="Turn off ending-soon emails")
NOTICE = Notice("auction", lambda title, _seller: f"{title} ends within the hour.")
