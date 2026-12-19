"""Every lot the signed-in person bid on."""

from fastapi import APIRouter, Depends

from app.dependencies import current_user
from app.ops.errors import NotAvailable
from app.schemas.my_bids import MyBidsOut

router = APIRouter(
    prefix="/api/my-bids", tags=["my bids"], dependencies=[Depends(current_user)]
)


@router.get("")
async def read_my_bids() -> MyBidsOut:
    raise NotAvailable
