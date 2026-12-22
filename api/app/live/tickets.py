"""One-minute tickets that tell a live connection who is watching (REQ-5 AC1, AC5).

A browser cannot send its session cookie to the API's own host, so it asks for a ticket through
`/api` and sends it as its live connection's first message, never in an address.
"""

import secrets
from datetime import datetime, timedelta
from typing import NamedTuple

from sqlalchemy import Exists, exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.sessions import hash_token
from app.db.models import LiveTicket, Session, User

LASTS = timedelta(minutes=1)


class Ticket(NamedTuple):
    ticket: str
    expires_at: datetime


class Watcher(NamedTuple):
    """Who a used ticket says is watching, and the session that vouches for them."""

    user_id: int
    session_hash: str


async def make(db: AsyncSession, user_id: int, session_token: str) -> Ticket:
    """A new ticket for this user's session. Only its hash is kept."""
    ticket = secrets.token_urlsafe(32)
    expires_at: datetime = (
        await db.execute(select(func.clock_timestamp() + LASTS))
    ).scalar_one()
    db.add(
        LiveTicket(
            token_hash=hash_token(ticket),
            user_id=user_id,
            session_hash=hash_token(session_token),
            expires_at=expires_at,
        )
    )
    await db.commit()
    return Ticket(ticket, expires_at)


async def use(db: AsyncSession, ticket: str) -> Watcher | None:
    """Who the ticket was made for, once, within its minute, while its session lasts. None for
    any other ticket."""
    row = (
        await db.execute(
            update(LiveTicket)
            .where(
                LiveTicket.token_hash == hash_token(ticket),
                LiveTicket.used_at.is_(None),
                LiveTicket.expires_at > func.clock_timestamp(),
                _session_lasts(LiveTicket.session_hash, LiveTicket.user_id),
            )
            .values(used_at=func.clock_timestamp())
            .returning(LiveTicket.user_id, LiveTicket.session_hash)
        )
    ).first()
    await db.commit()
    if row is None or row.session_hash is None:
        return None
    return Watcher(row.user_id, row.session_hash)


async def lasts(db: AsyncSession, watcher: Watcher) -> bool:
    """Whether the session behind a used ticket is still signed in."""
    return bool(
        await db.scalar(select(_session_lasts(watcher.session_hash, watcher.user_id)))
    )


def _session_lasts(session_hash: object, user_id: object) -> Exists:
    """The session is there, unexpired by the database's clock, and its account not deleted."""
    return exists().where(
        Session.token_hash == session_hash,
        Session.user_id == user_id,
        Session.expires_at > func.clock_timestamp(),
        User.id == Session.user_id,
        User.deleted_at.is_(None),
    )
