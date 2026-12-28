"""A bidder who did not win, at the close. Its subject is the auction
(docs/mockup.html#m-lost)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions.bidding import dollars
from app.db.models import Auction, Listing, Notification
from app.notify.email import Email, Kind
from app.notify.messages._notice import Notice


async def _write(db: AsyncSession, notification: Notification) -> Email:
    auction, listing = (
        await db.execute(
            select(Auction, Listing)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Auction.id == notification.subject_id)
        )
    ).one()
    return Email(
        subject=f"{listing.title} has ended",
        heading="You didn’t win this one",
        paragraphs=(
            (
                f"{listing.title} sold for {dollars(auction.current_price_cents)}."
                " You can check the result yourself."
            ),
        ),
        button="Verify result",
        # The closed lot is where its result is checked (STR-33).
        path=f"/lots/{listing.lot_number}",
    )


KIND = Kind(_write, turn_off="Turn off these emails")
NOTICE = Notice("auction", lambda title, _seller: f"You didn’t win {title}.")
