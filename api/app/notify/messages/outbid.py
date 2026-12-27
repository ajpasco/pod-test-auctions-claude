"""A bidder's maximum was passed. Its subject is their bid that led (docs/mockup.html#m-outbid)."""

from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.bidding import dollars
from app.db.models import Auction, Bid, Listing, Notification
from app.notify.email import Email, Kind
from app.notify.messages._notice import Notice

# An account has no time zone, so the time names its own, as the invite's does.
_ZONE = ZoneInfo("America/New_York")


def when(at: datetime) -> str:
    """Dec 19, 7:53 PM EST."""
    return f"{at.astimezone(_ZONE):%b %-d, %-I:%M %p %Z}"


async def _write(db: AsyncSession, notification: Notification) -> Email:
    maximum, auction, listing = (
        await db.execute(
            select(Bid.maximum_cents, Auction, Listing)
            .join(Auction, Auction.id == Bid.auction_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Bid.id == notification.subject_id)
        )
    ).one()
    return Email(
        subject=f"You’ve been outbid on {listing.title}",
        heading="You’ve been outbid",
        paragraphs=(
            (
                f"{listing.title} is now at {dollars(auction.current_price_cents)}. Your maximum"
                f" was {dollars(maximum)}. It ends {when(auction.ends_at)}."
            ),
        ),
        button="Raise bid",
        path=f"/lots/{listing.lot_number}",
    )


KIND = Kind(_write, turn_off="Turn off outbid emails")
NOTICE = Notice("bid", lambda title, _seller: f"You’ve been outbid on {title}.")
