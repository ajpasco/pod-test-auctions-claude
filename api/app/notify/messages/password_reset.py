"""A link that sets a new password. Its subject is the link's row (docs/mockup.html, Emails)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import link_tokens
from app.db.models import AccountToken, Notification
from app.notify.email import Email, Kind


async def _write(db: AsyncSession, notification: Notification) -> Email:
    token = await link_tokens.make(db, AccountToken, notification.subject_id)
    return Email(
        subject="Reset your password",
        heading="Reset your password",
        paragraphs=("Choose a new password with this link.",),
        button="Choose a new password",
        path=f"/reset-password?token={token}",
        note="This link works once, for 1 hour. If you didn't ask for it, ignore this email.",
    )


KIND = Kind(_write)
# The bell never lists a link email (REQ-23 AC4).
NOTICE = None
