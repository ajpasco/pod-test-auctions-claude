"""What everyone can see of an account."""

from fastapi import APIRouter

from app.ops.errors import NotAvailable
from app.schemas.fields import Id
from app.schemas.profiles import ProfileOut

public = APIRouter(prefix="/api/profiles", tags=["profiles"])


@public.get("/{account_id}")
async def read_profile(account_id: Id) -> ProfileOut:
    raise NotAvailable
