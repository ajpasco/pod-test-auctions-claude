"""The lots in the browse page's banner."""

from fastapi import APIRouter

from app.dependencies import DbSession
from app.listings.featured import featured
from app.schemas.featured import FeaturedOut

public = APIRouter(prefix="/api/featured", tags=["featured"])


@public.get("")
async def read_featured(db: DbSession) -> FeaturedOut:
    return FeaturedOut.model_validate(await featured(db), from_attributes=True)
