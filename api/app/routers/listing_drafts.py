"""The signed-in seller's drafts. Nobody else can see one."""

from fastapi import APIRouter, Depends

from app.dependencies import (
    CurrentUser,
    DbSession,
    csrf_check,
    current_user,
    require_confirmed_email,
    require_not_suspended,
)
from app.listings import drafts, photos
from app.schemas.fields import Id
from app.schemas.listing_drafts import DraftIn, DraftOut, PublishedOut

router = APIRouter(
    prefix="/api/listing-drafts",
    tags=["listing drafts"],
    dependencies=[
        Depends(current_user),
        Depends(require_confirmed_email),
        Depends(require_not_suspended),
    ],
)


async def _shown(db: DbSession, draft: drafts.Draft) -> DraftOut:
    fields = {name: getattr(draft, name, None) for name in DraftOut.model_fields}
    fields["photos"] = await photos.of_listing(db, draft.id)
    return DraftOut.model_validate(fields, from_attributes=True)


@router.post("", dependencies=[Depends(csrf_check)])
async def start_draft(db: DbSession, user: CurrentUser) -> DraftOut:
    """Gives the seller their draft, making one if they have none."""
    return await _shown(db, await drafts.start(db, user.id))


@router.get("/{listing_id}")
async def read_draft(listing_id: Id, db: DbSession, user: CurrentUser) -> DraftOut:
    return await _shown(db, await drafts.read(db, user.id, listing_id))


@router.put("/{listing_id}", dependencies=[Depends(csrf_check)])
async def save_draft(
    listing_id: Id, draft: DraftIn, db: DbSession, user: CurrentUser
) -> DraftOut:
    """Saves what is filled in so far, gaps and all."""
    return await _shown(
        db, await drafts.save(db, user.id, listing_id, draft.model_dump())
    )


@router.get("/{listing_id}/preview")
async def preview_draft(listing_id: Id, db: DbSession, user: CurrentUser) -> DraftOut:
    """The draft, once it has no gaps. Otherwise each missing field's message."""
    draft = await drafts.read(db, user.id, listing_id)
    shown = await _shown(db, draft)
    await drafts.check(db, draft, {photo.state for photo in shown.photos})
    return shown


@router.post("/{listing_id}/publish", dependencies=[Depends(csrf_check)])
async def publish_draft(
    listing_id: Id, db: DbSession, user: CurrentUser
) -> PublishedOut:
    """Makes the listing public and schedules its auction."""
    listing = await drafts.to_publish(db, user.id, listing_id)
    # Read after the lock, so no photo changes between the check and the publishing.
    states = {photo.state for photo in await photos.of_listing(db, listing.id)}
    published = await drafts.publish(db, listing, states)
    return PublishedOut.model_validate(published, from_attributes=True)
