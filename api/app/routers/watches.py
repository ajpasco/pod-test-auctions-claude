"""The lots the signed-in person watches."""

from fastapi import APIRouter, Depends

from app import tasks
from app.dependencies import CurrentUser, DbSession, csrf_check, current_user
from app.listings import watches
from app.schemas.fields import Id
from app.schemas.pages import Page
from app.schemas.watches import WatchesOut

router = APIRouter(
    prefix="/api", tags=["watches"], dependencies=[Depends(current_user)]
)

# The watch is saved by then, so a slower queue is left to the sweep, within a minute.
QUEUE_SECONDS = 1


@router.get("/watches")
async def read_watches(
    db: DbSession, user: CurrentUser, page: Page | None = None
) -> WatchesOut:
    """The lots the person watches, closed and cancelled ones too, 24 a page. Without `page`,
    every one, as the last release's front end asks (REQ-21 AC3)."""
    return WatchesOut.model_validate(
        await watches.watched(db, user.id, page), from_attributes=True
    )


@router.put(
    "/auctions/{auction_id}/watch", status_code=204, dependencies=[Depends(csrf_check)]
)
async def watch(auction_id: Id, db: DbSession, user: CurrentUser) -> None:
    if job := await watches.watch(db, user.id, auction_id):
        await tasks.start_or_leave(job, QUEUE_SECONDS, wanted=True, wait=0)


@router.delete(
    "/auctions/{auction_id}/watch", status_code=204, dependencies=[Depends(csrf_check)]
)
async def stop_watching(auction_id: Id, db: DbSession, user: CurrentUser) -> None:
    await watches.stop(db, user.id, auction_id)
