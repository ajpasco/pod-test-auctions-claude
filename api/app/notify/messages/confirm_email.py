"""A link that confirms an address. Its subject is the link's row (docs/mockup.html, Emails)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import link_tokens
from app.db.models import AccountToken, Notification
from app.notify.email import Email, Kind


async def _write(db: AsyncSession, notification: Notification) -> Email:
    token = await link_tokens.make(db, AccountToken, notification.subject_id)
    return Email(
        subject="Confirm your email",
        heading="Confirm your email",
        paragraphs=("Confirm this address to start bidding and selling.",),
        button="Confirm email",
        path=f"/confirm-email?token={token}",
        note="This link works for 24 hours.",
    )


KIND = Kind(_write)
# The bell never lists a link email (REQ-23 AC4).
NOTICE = None
