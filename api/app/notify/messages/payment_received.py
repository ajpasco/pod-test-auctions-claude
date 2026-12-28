"""The email to each side once an order is paid. Its subject is the order
(docs/mockup.html#m-paid, #m-paid-seller)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.auctions.bidding import dollars
from app.db.models import Auction, Listing, Notification, Order, User
from app.notify.email import Email, Kind
from app.notify.messages._notice import Notice


async def _write(db: AsyncSession, notification: Notification) -> Email:
    buyer, seller = aliased(User), aliased(User)
    order, listing, bought_by, sold_by = (
        await db.execute(
            select(Order, Listing, buyer, seller)
            .join(Auction, Auction.id == Order.auction_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .join(buyer, buyer.id == Order.buyer_id)
            .join(seller, seller.id == Order.seller_id)
            .where(Order.id == notification.subject_id)
        )
    ).one()
    price = dollars(order.final_price_cents)
    buyer_name = bought_by.display_name or "Deleted user"
    if notification.user_id == order.buyer_id:
        subject = f"Payment received for {listing.title}"
        paragraph = (
            f"You paid {price} for {listing.title} in test mode. You can now rate"
            f" {sold_by.display_name or 'Deleted user'}."
        )
    else:
        subject = f"{buyer_name} paid for {listing.title}"
        paragraph = (
            f"{buyer_name} paid {price} for {listing.title} in test mode. After the"
            f" {dollars(order.fee_cents)} fee, you’re owed"
            f" {dollars(order.seller_amount_cents)}."
        )
    return Email(
        subject=subject,
        heading="Payment received",
        paragraphs=(paragraph,),
        button="View order",
        path=f"/orders/{order.id}",
    )


KIND = Kind(_write, turn_off="Turn off payment emails")
NOTICE = Notice("order", lambda title, _seller: f"Payment received for {title}.")
