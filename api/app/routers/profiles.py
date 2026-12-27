"""What everyone can see of an account."""

from fastapi import APIRouter

from app.accounts import profiles
from app.dependencies import DbSession, Viewer
from app.schemas.fields import Id
from app.schemas.pages import Page
from app.schemas.profiles import ProfileOut

public = APIRouter(prefix="/api/profiles", tags=["profiles"])


@public.get("/{account_id}")
async def read_profile(
    db: DbSession, viewer: Viewer, account_id: Id, page: Page | None = None
) -> ProfileOut:
    """An account's public profile, with its listings 24 a page. Without `page`, every listing,
    as the last release's front end asks (REQ-21 AC3)."""
    # Only an admin who is not suspended sees the unpaid count (REQ-8 AC4).
    admin = viewer is not None and viewer.is_admin and viewer.suspended_at is None
    return ProfileOut.model_validate(
        await profiles.public_profile(
            db, account_id, with_unpaid_count=admin, page=page
        ),
        from_attributes=True,
    )
