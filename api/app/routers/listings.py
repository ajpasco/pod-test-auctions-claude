"""The signed-in seller's own published listings, until the first bid."""

from fastapi import APIRouter, Depends

from app.auctions import cancelling
from app.dependencies import (
    CurrentUser,
    DbSession,
    csrf_check,
    current_user,
    require_confirmed_email,
    require_not_suspended,
)
from app.listings import editing, photos
from app.schemas.fields import Id
from app.schemas.listings import ListingIn, ListingOut

router = APIRouter(
    prefix="/api/listings", tags=["listings"], dependencies=[Depends(current_user)]
)


async def _shown(db: DbSession, listing: editing.Editable) -> ListingOut:
    fields = {name: getattr(listing, name, None) for name in ListingOut.model_fields}
    fields["photos"] = await photos.of_listing(db, listing.id)
    return ListingOut.model_validate(fields, from_attributes=True)


@router.get("/{listing_id}")
async def read_listing(listing_id: Id, db: DbSession, user: CurrentUser) -> ListingOut:
    """The listing as its seller edits it."""
    return await _shown(db, await editing.read(db, user.id, listing_id))


@router.put(
    "/{listing_id}",
    dependencies=[
        Depends(require_confirmed_email),
        Depends(require_not_suspended),
        Depends(csrf_check),
    ],
)
async def save_listing(
    listing_id: Id, listing: ListingIn, db: DbSession, user: CurrentUser
) -> ListingOut:
    """Saves an edit, until the first bid. Once the listing is Live, its starting price, start and
    length must be sent as they are."""
    edit = await editing.to_edit(db, user.id, listing_id)
    # Read after the lock, so no photo changes between the check and the save.
    states = {photo.state for photo in await photos.of_listing(db, listing_id)}
    saved = await editing.save(db, edit, listing.model_dump(), states)
    return await _shown(db, saved)


@router.post(
    "/{listing_id}/cancel", status_code=204, dependencies=[Depends(csrf_check)]
)
async def cancel_listing(listing_id: Id, db: DbSession, user: CurrentUser) -> None:
    """Cancels the auction for good, until the first bid. Cancelling again gives the same
    answer."""
    await cancelling.cancel_own(db, user.id, listing_id)
