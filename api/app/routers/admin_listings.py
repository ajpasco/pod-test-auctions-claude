"""Finding and removing listings."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app import tasks
from app.admin import listings
from app.dependencies import AdminUser, DbSession, csrf_check, require_admin
from app.schemas.admin_listings import (
    AdminListingOut,
    AdminListingsOut,
    AdminListingsQueryIn,
)
from app.schemas.fields import Id, ReasonIn

router = APIRouter(
    prefix="/api/admin/listings",
    tags=["admin listings"],
    dependencies=[Depends(require_admin)],
)

# The removal is saved by then, so a queue slower than this is left to the sweep, which starts the
# emails within a minute.
QUEUE_SECONDS = 1


@router.get("")
async def find_listings(
    query: Annotated[AdminListingsQueryIn, Query()], db: DbSession
) -> AdminListingsOut:
    found = await listings.find(db, query.search, query.page)
    return AdminListingsOut.model_validate(found, from_attributes=True)


@router.post("/{listing_id}/remove", dependencies=[Depends(csrf_check)])
async def remove_listing(
    listing_id: Id, form: ReasonIn, db: DbSession, admin: AdminUser
) -> AdminListingOut:
    """Cancels the auction and records why."""
    row, jobs = await listings.remove(db, admin.id, listing_id, form.reason)
    for job in jobs:
        await tasks.start_or_leave(job, QUEUE_SECONDS, wanted=True, wait=0)
    return AdminListingOut.model_validate(row, from_attributes=True)
