"""Orders, each open only to its buyer and its seller."""

from fastapi import APIRouter, Depends

from app.dependencies import CurrentUser, DbSession, current_user
from app.payments import orders
from app.schemas.fields import Id
from app.schemas.orders import BuyerOrderOut, OrderOut, SellerOrderOut

router = APIRouter(
    prefix="/api/orders", tags=["orders"], dependencies=[Depends(current_user)]
)


@router.get("/{order_id}")
async def read_order(order_id: Id, db: DbSession, user: CurrentUser) -> OrderOut:
    """The order, with the fee and the amount owed only for its seller (REQ-8 AC8). Anyone else is
    told there is no such order. A suspended buyer can still open theirs."""
    order = await orders.read(db, order_id, user)
    if order.role == "buyer":
        return BuyerOrderOut.model_validate(order, from_attributes=True)
    return SellerOrderOut.model_validate(order, from_attributes=True)
