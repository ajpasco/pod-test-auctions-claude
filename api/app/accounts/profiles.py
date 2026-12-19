"""What an account shows about itself."""

from dataclasses import dataclass

from app.db.models import User


@dataclass(frozen=True)
class OwnProfile:
    display_name: str


def own_profile(user: User) -> OwnProfile:
    """What the signed-in user sees of their own account."""
    return OwnProfile(display_name=user.display_name or "")
