"""Orders, each open only to its buyer and its seller."""

from fastapi import APIRouter, Depends

from app.dependencies import current_user
from app.ops.errors import NotAvailable
from app.schemas.fields import Id
from app.schemas.orders import OrderOut

router = APIRouter(
    prefix="/api/orders", tags=["orders"], dependencies=[Depends(current_user)]
)


@router.get("/{order_id}")
async def read_order(order_id: Id) -> OrderOut:
    raise NotAvailable
