"""The signed-in person's notices, for the bell (REQ-23)."""

from fastapi import APIRouter, Depends

from app.dependencies import CurrentUser, DbSession, csrf_check, current_user
from app.notify import notices
from app.schemas.notices import NoticeOut, NoticesOut, NoticesSeenIn

router = APIRouter(
    prefix="/api", tags=["notices"], dependencies=[Depends(current_user)]
)


@router.get("/notices")
async def read_notices(db: DbSession, user: CurrentUser) -> NoticesOut:
    """The 20 newest notices, newest first, and whether one is new to the panel."""
    found = await notices.newest(db, user.id)
    return NoticesOut(
        notices=[NoticeOut.model_validate(n, from_attributes=True) for n in found],
        has_new=await notices.has_new(db, user.id),
    )


@router.post("/notices/seen", status_code=204, dependencies=[Depends(csrf_check)])
async def mark_notices_seen(
    seen: NoticesSeenIn, db: DbSession, user: CurrentUser
) -> None:
    """Marks every notice up to `id` as seen. The mark never moves back, nor past the newest."""
    await notices.mark_seen(db, user.id, seen.id)
