"""Every listing the signed-in person published."""

from fastapi import APIRouter, Depends

from app.dependencies import current_user
from app.ops.errors import NotAvailable
from app.schemas.my_listings import MyListingsOut

router = APIRouter(
    prefix="/api/my-listings",
    tags=["my listings"],
    dependencies=[Depends(current_user)],
)


@router.get("")
async def read_my_listings() -> MyListingsOut:
    raise NotAvailable
