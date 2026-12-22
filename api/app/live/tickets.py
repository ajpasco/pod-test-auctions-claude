"""One-minute tickets that tell a live connection who is watching (REQ-5 AC1, AC5).

A browser cannot send its session cookie to the API's own host, so it asks for a ticket through
`/api` and sends it as its live connection's first message, never in an address.
"""

import secrets
from datetime import datetime, timedelta
from typing import NamedTuple

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.sessions import hash_token
from app.db.models import LiveTicket

LASTS = timedelta(minutes=1)


class Ticket(NamedTuple):
    ticket: str
    expires_at: datetime


async def make(db: AsyncSession, user_id: int) -> Ticket:
    """A new ticket for this user. Only its hash is kept."""
    ticket = secrets.token_urlsafe(32)
    expires_at: datetime = (
        await db.execute(select(func.clock_timestamp() + LASTS))
    ).scalar_one()
    db.add(
        LiveTicket(
            token_hash=hash_token(ticket), user_id=user_id, expires_at=expires_at
        )
    )
    await db.commit()
    return Ticket(ticket, expires_at)


async def use(db: AsyncSession, ticket: str) -> int | None:
    """The user the ticket was made for, once, within its minute. None for any other ticket."""
    user_id = await db.scalar(
        update(LiveTicket)
        .where(
            LiveTicket.token_hash == hash_token(ticket),
            LiveTicket.used_at.is_(None),
            LiveTicket.expires_at > func.clock_timestamp(),
        )
        .values(used_at=func.clock_timestamp())
        .returning(LiveTicket.user_id)
    )
    await db.commit()
    return user_id
