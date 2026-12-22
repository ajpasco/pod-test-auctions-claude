"""The lots in the browse page's banner."""

from fastapi import APIRouter

from app.dependencies import DbSession, Viewer
from app.listings.featured import featured
from app.schemas.featured import FeaturedOut

public = APIRouter(prefix="/api/featured", tags=["featured"])


@public.get("")
async def read_featured(db: DbSession, viewer: Viewer) -> FeaturedOut:
    found = await featured(db, viewer.id if viewer else None)
    return FeaturedOut.model_validate(found, from_attributes=True)
