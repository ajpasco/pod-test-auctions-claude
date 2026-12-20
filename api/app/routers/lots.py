"""Browsing and opening lots. Everyone sees the same, and a signed-in person also their own standing."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.dependencies import DbSession, Viewer
from app.listings import browse, lot_view
from app.ops.errors import NotAvailable
from app.schemas.fields import Id
from app.schemas.lots import LotOut, LotsOut, LotsQueryIn

public = APIRouter(prefix="/api/lots", tags=["lots"])


@public.get("")
async def read_lots(
    db: DbSession, viewer: Viewer, query: Annotated[LotsQueryIn, Query()]
) -> LotsOut:
    # STR-18 and STR-19 bring the other views, sorting, filters and search.
    if query != LotsQueryIn(page=query.page):
        raise NotAvailable
    return LotsOut.model_validate(
        await browse.live(db, query.page), from_attributes=True
    )


@public.get("/{lot_number}")
async def read_lot(db: DbSession, viewer: Viewer, lot_number: Id) -> LotOut:
    return LotOut.model_validate(
        await lot_view.read(db, lot_number, viewer), from_attributes=True
    )
