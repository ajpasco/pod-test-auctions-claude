"""The lots the signed-in person watches."""

from fastapi import APIRouter, Depends

from app.dependencies import CurrentUser, DbSession, csrf_check, current_user
from app.listings import watches
from app.schemas.fields import Id
from app.schemas.watches import WatchesOut

router = APIRouter(
    prefix="/api", tags=["watches"], dependencies=[Depends(current_user)]
)


@router.get("/watches")
async def read_watches(db: DbSession, user: CurrentUser) -> WatchesOut:
    """Every lot the person watches, closed and cancelled ones too."""
    return WatchesOut.model_validate(
        await watches.watched(db, user.id), from_attributes=True
    )


@router.put(
    "/auctions/{auction_id}/watch", status_code=204, dependencies=[Depends(csrf_check)]
)
async def watch(auction_id: Id, db: DbSession, user: CurrentUser) -> None:
    await watches.watch(db, user.id, auction_id)


@router.delete(
    "/auctions/{auction_id}/watch", status_code=204, dependencies=[Depends(csrf_check)]
)
async def stop_watching(auction_id: Id, db: DbSession, user: CurrentUser) -> None:
    await watches.stop(db, user.id, auction_id)
