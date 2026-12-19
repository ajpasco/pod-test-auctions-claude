"""The signed-in seller's own published listings, until the first bid."""

from fastapi import APIRouter, Depends

from app.dependencies import (
    csrf_check,
    current_user,
    require_confirmed_email,
    require_not_suspended,
)
from app.ops.errors import NotAvailable
from app.schemas.fields import Id
from app.schemas.listings import ListingIn, ListingOut

router = APIRouter(
    prefix="/api/listings", tags=["listings"], dependencies=[Depends(current_user)]
)


@router.get("/{listing_id}")
async def read_listing(listing_id: Id) -> ListingOut:
    raise NotAvailable


@router.put(
    "/{listing_id}",
    dependencies=[
        Depends(require_confirmed_email),
        Depends(require_not_suspended),
        Depends(csrf_check),
    ],
)
async def save_listing(listing_id: Id, listing: ListingIn) -> ListingOut:
    raise NotAvailable


@router.post(
    "/{listing_id}/cancel", status_code=204, dependencies=[Depends(csrf_check)]
)
async def cancel_listing(listing_id: Id) -> None:
    """Cancels the auction for good."""
    raise NotAvailable
