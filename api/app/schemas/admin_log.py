from typing import Literal

from pydantic import AwareDatetime, BaseModel

from app.schemas.pages import PageOut


class AdminLogEntryOut(BaseModel):
    """One admin action. Names are looked up when it is read: a deleted account's is "Deleted
    user"."""

    id: int
    action: Literal["invite", "remove_listing", "remove_rating", "suspend", "restore"]
    admin_name: str
    created_at: AwareDatetime
    reason: str | None
    # The account acted on, the writer of a removed rating, or who used an invite.
    account_name: str | None
    lot_number: int | None
    invite_state: Literal["waiting", "used", "expired"] | None
    # Only while the invite is waiting.
    invited_email: str | None


class AdminLogOut(PageOut):
    entries: list[AdminLogEntryOut]
