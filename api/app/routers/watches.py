"""The lots the signed-in person watches."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, current_user
from app.ops.errors import NotAvailable
from app.schemas.fields import Id
from app.schemas.watches import WatchesOut

router = APIRouter(
    prefix="/api", tags=["watches"], dependencies=[Depends(current_user)]
)


@router.get("/watches")
async def read_watches() -> WatchesOut:
    raise NotAvailable


@router.put(
    "/auctions/{auction_id}/watch", status_code=204, dependencies=[Depends(csrf_check)]
)
async def watch(auction_id: Id) -> None:
    raise NotAvailable


@router.delete(
    "/auctions/{auction_id}/watch", status_code=204, dependencies=[Depends(csrf_check)]
)
async def stop_watching(auction_id: Id) -> None:
    raise NotAvailable
