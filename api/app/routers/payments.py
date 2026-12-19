"""Paying for an order, on the payment provider's page. Only the buyer can."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, current_user
from app.ops.errors import NotAvailable
from app.schemas.fields import Id
from app.schemas.payments import CheckoutOut, PaymentOut

router = APIRouter(
    prefix="/api/orders/{order_id}/payment",
    tags=["payments"],
    dependencies=[Depends(current_user)],
)


@router.post("", dependencies=[Depends(csrf_check)])
async def start_payment(order_id: Id) -> CheckoutOut:
    """Gives the address of the order's open payment page, making one if needed."""
    raise NotAvailable


@router.post("/check", dependencies=[Depends(csrf_check)])
async def check_payment(order_id: Id) -> PaymentOut:
    """Asks the provider for the result, once the buyer is back from its page."""
    raise NotAvailable
