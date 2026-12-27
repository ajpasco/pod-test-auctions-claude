"""An admin removed a listing: to its seller, and to each of its bidders. Its subject is the
auction. It gives no reason, which only the admin log holds (D-22; docs/mockup.html#m-removed,
#m-removed-seller)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Listing, Notification
from app.notify.email import Email, Kind
from app.notify.messages._notice import Notice


async def _write(db: AsyncSession, notification: Notification) -> Email:
    listing = (
        await db.scalars(
            select(Listing)
            .join(Auction, Auction.listing_id == Listing.id)
            .where(Auction.id == notification.subject_id)
        )
    ).one()
    if notification.user_id == listing.seller_id:
        return Email(
            subject="Your listing was removed",
            heading="Your listing was removed",
            paragraphs=(
                f"An admin removed {listing.title}, and its auction is cancelled.",
            ),
            button="See my listings",
            path="/my-listings",
        )
    return Email(
        subject=f"{listing.title} was cancelled",
        heading="This auction was cancelled",
        paragraphs=(
            (
                f"An admin removed {listing.title}."
                " Your bid no longer counts, and no payment is due."
            ),
        ),
        button="View lot",
        path=f"/lots/{listing.lot_number}",
    )


# Every bidder and the seller must hear of it, so it cannot be turned off.
KIND = Kind(_write)


def _removed(title: str, seller: bool) -> str:
    return f"Your listing {title} was removed." if seller else f"{title} was cancelled."


NOTICE = Notice("auction", _removed)
