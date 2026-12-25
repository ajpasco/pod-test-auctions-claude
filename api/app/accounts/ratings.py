"""The buyer rating the seller of a paid order, once (REQ-9 AC1, AC3)."""

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.errors import AlreadyRated, OnlyTheBuyerRates, OrderNotPaid
from app.db.models import Order, Rating, User
from app.payments.errors import OrderNotFound
from app.payments.orders import GivenRating


async def rate(
    db: AsyncSession, order_id: int, rater: User, stars: int, comment: str
) -> GivenRating:
    """Records the buyer's rating of the seller. Raises OrderNotFound for anyone but the order's
    two sides, OnlyTheBuyerRates for its seller, OrderNotPaid before payment and AlreadyRated
    for a second try. The order and rater's unique key keeps a double click to one rating."""
    order = await db.get(Order, order_id)
    if order is None or rater.id not in (order.buyer_id, order.seller_id):
        raise OrderNotFound
    if rater.id != order.buyer_id:
        raise OnlyTheBuyerRates
    if order.status != "paid":
        raise OrderNotPaid
    added = await db.scalar(
        insert(Rating)
        .values(
            order_id=order.id,
            rater_id=rater.id,
            rated_id=order.seller_id,
            stars=stars,
            comment=comment or None,
        )
        .on_conflict_do_nothing(index_elements=["order_id", "rater_id"])
        .returning(Rating.id)
    )
    if added is None:
        raise AlreadyRated
    await db.commit()
    return GivenRating(stars, comment or None)
