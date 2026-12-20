"""The photos of the signed-in seller's own draft or listing."""

from fastapi import APIRouter, Depends

from app import tasks
from app.dependencies import (
    CurrentUser,
    DbSession,
    csrf_check,
    current_user,
    require_confirmed_email,
    require_not_suspended,
)
from app.listings import photos
from app.schemas.fields import Id
from app.schemas.listing_photos import PhotoIn, PhotoOut, PhotosOut, PhotoUploadOut

router = APIRouter(
    prefix="/api/listings/{listing_id}/photos",
    tags=["listing photos"],
    dependencies=[
        Depends(current_user),
        Depends(require_confirmed_email),
        Depends(require_not_suspended),
    ],
)


@router.get("")
async def read_photos(listing_id: Id, db: DbSession, user: CurrentUser) -> PhotosOut:
    return PhotosOut.model_validate(
        {"photos": await photos.read(db, user.id, listing_id)}, from_attributes=True
    )


@router.post("", status_code=201, dependencies=[Depends(csrf_check)])
async def add_photo(
    listing_id: Id, photo: PhotoIn, db: DbSession, user: CurrentUser
) -> PhotoUploadOut:
    """Gives a signed address to send one file to."""
    added, address = await photos.add(db, user.id, listing_id, photo.content_type)
    return PhotoUploadOut.model_validate(
        {"photo": added, "upload_url": address}, from_attributes=True
    )


@router.post("/{photo_id}/uploaded", dependencies=[Depends(csrf_check)])
async def finish_photo(
    listing_id: Id, photo_id: Id, db: DbSession, user: CurrentUser
) -> PhotoOut:
    """Says the file has been sent, so it can be checked."""
    photo, job = await photos.finish(db, user.id, listing_id, photo_id)
    if job:
        await tasks.start(job)
    return PhotoOut.model_validate(photo, from_attributes=True)


@router.delete("/{photo_id}", status_code=204, dependencies=[Depends(csrf_check)])
async def remove_photo(
    listing_id: Id, photo_id: Id, db: DbSession, user: CurrentUser
) -> None:
    await photos.remove(db, user.id, listing_id, photo_id)
