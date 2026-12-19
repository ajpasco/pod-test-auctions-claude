"""The signed-in seller's drafts. Nobody else can see one."""

from fastapi import APIRouter, Depends

from app.dependencies import (
    csrf_check,
    current_user,
    require_confirmed_email,
    require_not_suspended,
)
from app.ops.errors import NotAvailable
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


@router.post("", dependencies=[Depends(csrf_check)])
async def start_draft() -> DraftOut:
    """Gives the seller their draft, making one if they have none."""
    raise NotAvailable


@router.get("/{listing_id}")
async def read_draft(listing_id: Id) -> DraftOut:
    raise NotAvailable


@router.put("/{listing_id}", dependencies=[Depends(csrf_check)])
async def save_draft(listing_id: Id, draft: DraftIn) -> DraftOut:
    raise NotAvailable


@router.get("/{listing_id}/preview")
async def preview_draft(listing_id: Id) -> DraftOut:
    """The draft, once it has no gaps. Otherwise each missing field's message."""
    raise NotAvailable


@router.post("/{listing_id}/publish", dependencies=[Depends(csrf_check)])
async def publish_draft(listing_id: Id) -> PublishedOut:
    """Makes the listing public and schedules its auction."""
    raise NotAvailable
