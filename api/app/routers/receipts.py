"""Finding a bid by its receipt code."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.dependencies import Viewer, current_user
from app.ops.errors import NotAvailable
from app.schemas.receipts import ReceiptOut, SavedReceiptsOut

public = APIRouter(prefix="/api/receipts", tags=["receipts"])
router = APIRouter(
    prefix="/api/receipts", tags=["receipts"], dependencies=[Depends(current_user)]
)


@router.get("")
async def read_saved_receipts() -> SavedReceiptsOut:
    raise NotAvailable


@public.get("/{code}")
async def read_receipt(
    viewer: Viewer, code: Annotated[str, Path(max_length=100)]
) -> ReceiptOut:
    raise NotAvailable
