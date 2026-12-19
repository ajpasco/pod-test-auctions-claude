"""The photos of the signed-in seller's own draft or listing."""

from fastapi import APIRouter, Depends

from app.dependencies import (
    csrf_check,
    current_user,
    require_confirmed_email,
    require_not_suspended,
)
from app.ops.errors import NotAvailable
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
async def read_photos(listing_id: Id) -> PhotosOut:
    raise NotAvailable


@router.post("", status_code=201, dependencies=[Depends(csrf_check)])
async def add_photo(listing_id: Id, photo: PhotoIn) -> PhotoUploadOut:
    """Gives a signed address to send one file to."""
    raise NotAvailable


@router.post("/{photo_id}/uploaded", dependencies=[Depends(csrf_check)])
async def finish_photo(listing_id: Id, photo_id: Id) -> PhotoOut:
    """Says the file has been sent, so it can be checked."""
    raise NotAvailable


@router.delete("/{photo_id}", status_code=204, dependencies=[Depends(csrf_check)])
async def remove_photo(listing_id: Id, photo_id: Id) -> None:
    raise NotAvailable
