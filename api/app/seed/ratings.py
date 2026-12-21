"""Sample ratings between the sample accounts: both sides of each paid sample order rate the other.
The sample orders come with STR-32 and STR-43, so until then this adds no rows."""

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db.models import Order, Rating, User
from app.seed.accounts import ACCOUNTS

# What buyers say of sellers, taken in turn. The mockup's profile shows the first two.
OF_SELLERS = (
    (5, "Packed beautifully and exactly as described."),
    (4, "Slow to reply, but the lens was perfect."),
    (5, None),
)
# What sellers say of buyers.
OF_BUYERS = ((5, "Paid quickly. A pleasure to deal with."),)


async def load(db: AsyncSession) -> None:
    """Rates each paid order between sample accounts once from each side. Running it again changes
    nothing, because each order and rater has one rating."""
    buyer, seller = aliased(User), aliased(User)
    orders = await db.scalars(
        select(Order)
        .join(buyer, buyer.id == Order.buyer_id)
        .join(seller, seller.id == Order.seller_id)
        .where(
            Order.status == "paid",
            buyer.email.in_(ACCOUNTS),
            seller.email.in_(ACCOUNTS),
        )
        .order_by(Order.id)
    )
    for place, order in enumerate(orders):
        given_at = order.paid_at or func.now()
        for rater, rated, (stars, comment) in (
            (order.buyer_id, order.seller_id, OF_SELLERS[place % len(OF_SELLERS)]),
            (order.seller_id, order.buyer_id, OF_BUYERS[place % len(OF_BUYERS)]),
        ):
            await db.execute(
                insert(Rating)
                .values(
                    order_id=order.id,
                    rater_id=rater,
                    rated_id=rated,
                    stars=stars,
                    comment=comment,
                    created_at=given_at,
                )
                .on_conflict_do_nothing(index_elements=["order_id", "rater_id"])
            )
