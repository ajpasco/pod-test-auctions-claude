"""Browsing and opening lots. Everyone sees the same, and a signed-in person also their own standing."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.dependencies import Viewer
from app.ops.errors import NotAvailable
from app.schemas.fields import Id
from app.schemas.lots import LotOut, LotsOut, LotsQueryIn

public = APIRouter(prefix="/api/lots", tags=["lots"])


@public.get("")
async def read_lots(viewer: Viewer, query: Annotated[LotsQueryIn, Query()]) -> LotsOut:
    raise NotAvailable


@public.get("/{lot_number}")
async def read_lot(viewer: Viewer, lot_number: Id) -> LotOut:
    raise NotAvailable
