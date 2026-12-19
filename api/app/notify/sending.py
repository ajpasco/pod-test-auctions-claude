"""Sends each email once. A row is claimed before its message goes to Postmark, and a claim is
given up only when Postmark certainly did not take the message."""

import logging

from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Invite, Notification, User
from app.notify import postmark
from app.notify.email import as_html, as_text
from app.notify.errors import NotSent, OutcomeUnknown
from app.notify.messages import KINDS
from app.settings import get_settings

log = logging.getLogger(__name__)


async def send(db: AsyncSession, notification_id: int) -> None:
    """Sends one notification, unless it was sent, skipped or claimed before."""
    settings = get_settings()
    claimed = await db.scalar(
        update(Notification)
        .where(
            Notification.id == notification_id,
            Notification.claimed_at.is_(None),
            Notification.sent_at.is_(None),
            Notification.skipped_at.is_(None),
        )
        .values(claimed_at=func.clock_timestamp())
        .returning(Notification)
    )
    if claimed is None:
        return

    kind = KINDS[claimed.kind]
    address = await _address(db, claimed, optional=kind.turn_off is not None)
    if address is None:
        claimed.claimed_at, claimed.skipped_at = None, func.clock_timestamp()
        await db.commit()
        return
    email = await kind.write(db, claimed)
    # The claim, and the hash of a link's token, are kept before anything is sent. If writing the
    # email failed, neither is.
    await db.commit()

    try:
        await postmark.deliver(
            settings,
            notification_id=notification_id,
            to=address,
            # A title in it can hold line breaks.
            subject=" ".join(email.subject.split()),
            html=as_html(email, kind, settings.app_origin),
            text=as_text(email, kind, settings.app_origin),
        )
    except NotSent:
        claimed.claimed_at = None
        await db.commit()
        raise
    except OutcomeUnknown as error:
        # The claim stays, so it is never resent. The sweep reports it to Sentry.
        fields = {"notification_id": notification_id, "reason": str(error)}
        log.warning("it is not known if an email was sent", extra={"fields": fields})
        return
    claimed.sent_at = func.clock_timestamp()
    await db.commit()


async def _address(
    db: AsyncSession, notification: Notification, *, optional: bool
) -> str | None:
    """Where to send it. None when the person turned this kind off, or their address is erased."""
    if notification.user_id is None:
        invite = await db.get_one(Invite, notification.invite_id)
        return invite.email
    user = await db.get_one(User, notification.user_id)
    if optional and notification.kind in user.emails_off:
        return None
    return user.email
