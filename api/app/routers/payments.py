"""Paying for an order, on the payment provider's page. Only the buyer can."""

from fastapi import APIRouter, Depends

from app import tasks
from app.dependencies import CurrentUser, DbSession, csrf_check, current_user
from app.payments import checkout, settle
from app.schemas.fields import Id
from app.schemas.payments import CheckoutOut, PaymentOut

router = APIRouter(
    prefix="/api/orders/{order_id}/payment",
    tags=["payments"],
    dependencies=[Depends(current_user)],
)

# Seconds to wait for the queue before leaving an email to the sweep.
QUEUE_SECONDS = 1


@router.post("", dependencies=[Depends(csrf_check)])
async def start_payment(order_id: Id, db: DbSession, user: CurrentUser) -> CheckoutOut:
    """Gives the address of the order's open payment page, making one if needed."""
    return CheckoutOut(url=await checkout.start(db, order_id, user))


@router.post("/check", dependencies=[Depends(csrf_check)])
async def check_payment(order_id: Id, db: DbSession, user: CurrentUser) -> PaymentOut:
    """Asks the provider for the result, once the buyer is back from its page."""
    outcome = await settle.check(db, order_id, user)
    for job in outcome.jobs:
        await tasks.start_or_leave(job, QUEUE_SECONDS, wanted=True, wait=0)
    return PaymentOut(state=outcome.state)
