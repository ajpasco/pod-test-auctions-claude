"""The lots in the browse page's banner."""

from fastapi import APIRouter

from app.dependencies import Viewer
from app.ops.errors import NotAvailable
from app.schemas.featured import FeaturedOut

public = APIRouter(prefix="/api/featured", tags=["featured"])


@public.get("")
async def read_featured(viewer: Viewer) -> FeaturedOut:
    raise NotAvailable
