"""Finding and removing listings."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.dependencies import csrf_check, require_admin
from app.ops.errors import NotAvailable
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


@router.get("")
async def find_listings(
    query: Annotated[AdminListingsQueryIn, Query()],
) -> AdminListingsOut:
    raise NotAvailable


@router.post("/{listing_id}/remove", dependencies=[Depends(csrf_check)])
async def remove_listing(listing_id: Id, form: ReasonIn) -> AdminListingOut:
    """Cancels the auction and records why."""
    raise NotAvailable
