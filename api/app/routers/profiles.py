"""What everyone can see of an account."""

from fastapi import APIRouter

from app.accounts import profiles
from app.dependencies import DbSession
from app.schemas.fields import Id
from app.schemas.profiles import ProfileOut

public = APIRouter(prefix="/api/profiles", tags=["profiles"])


@public.get("/{account_id}")
async def read_profile(db: DbSession, account_id: Id) -> ProfileOut:
    return ProfileOut.model_validate(
        await profiles.public_profile(db, account_id), from_attributes=True
    )
