"""Kinds of email that only the tests have. The text of the real ones comes with their features."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import link_tokens
from app.db.models import AccountToken, Notification
from app.notify.email import Email, Kind


async def _plain(_db: AsyncSession, notification: Notification) -> Email:
    return Email(
        # A title a person typed can hold line breaks. A subject cannot.
        subject=f"Test\r\nemail  {notification.subject_id}",
        heading="A test heading",
        paragraphs=("The first paragraph.", "Reason: fish & <b>chips</b>."),
        button="View lot",
        path="/lots/1268",
    )


async def _link(db: AsyncSession, notification: Notification) -> Email:
    token = await link_tokens.make(db, AccountToken, notification.subject_id)
    return Email(
        subject="Reset your test",
        heading="Reset your test",
        paragraphs=("Use this link.",),
        button="Open the link",
        path=f"/reset-password?token={token}",
        note="This link works once, for 1 hour.",
    )


async def _link_then_error(db: AsyncSession, notification: Notification) -> Email:
    email = await _link(db, notification)
    raise RuntimeError(f"failed on purpose after making {len(email.path)} characters")


TEST_KINDS = {
    "test_required": Kind(_plain),
    "test_optional": Kind(_plain, turn_off="Turn off test emails"),
    "test_link": Kind(_link),
    "test_link_then_error": Kind(_link_then_error),
}
