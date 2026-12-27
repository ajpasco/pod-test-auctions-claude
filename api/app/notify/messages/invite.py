"""An invite to join. Its subject is the invite's row (docs/mockup.html, Emails)."""

from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import link_tokens
from app.db.models import Invite, Notification
from app.notify.email import Email, Kind

# An invited person has no account and no known time zone, so the time names its own.
_ZONE = ZoneInfo("America/New_York")


async def _write(db: AsyncSession, notification: Notification) -> Email:
    invite = await db.get_one(Invite, notification.subject_id)
    token = await link_tokens.make(db, Invite, invite.id)
    expires = invite.expires_at.astimezone(_ZONE)
    return Email(
        subject="You're invited to Lotline",
        heading="You're invited to Lotline",
        paragraphs=(
            "Bid and sell in auctions that end fairly and that anyone can check.",
        ),
        button="Create your account",
        path=f"/join?token={token}",
        note=f"This link works once and expires {expires:%b %-d, %-I:%M %p %Z}.",
    )


KIND = Kind(_write)
# The bell never lists a link email (REQ-23 AC4).
NOTICE = None
