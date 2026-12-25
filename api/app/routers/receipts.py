"""Finding a bid by its receipt code."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.dependencies import CurrentUser, DbSession, Viewer, current_user
from app.log import receipts
from app.schemas.receipts import ReceiptOut, SavedReceiptsOut

public = APIRouter(prefix="/api/receipts", tags=["receipts"])
router = APIRouter(
    prefix="/api/receipts", tags=["receipts"], dependencies=[Depends(current_user)]
)


@router.get("")
async def read_saved_receipts(db: DbSession, user: CurrentUser) -> SavedReceiptsOut:
    return SavedReceiptsOut.model_validate(
        {"receipts": await receipts.saved(db, user.id)}, from_attributes=True
    )


@public.get("/{code}")
async def read_receipt(
    db: DbSession, viewer: Viewer, code: Annotated[str, Path(max_length=100)]
) -> ReceiptOut:
    found = await receipts.find(db, code, viewer.id if viewer else None)
    return ReceiptOut.model_validate(found, from_attributes=True)
