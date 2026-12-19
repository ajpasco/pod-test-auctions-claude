"""The secret in an emailed link. The task that sends the email makes it."""

import secrets

from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.sessions import hash_token
from app.db.models import AccountToken, Invite


async def make(
    db: AsyncSession, table: type[AccountToken | Invite], row_id: int
) -> str:
    """Gives a link's row a new token and returns it, to go in the email and nowhere else. The row
    keeps only its hash, saved by the caller's commit. A send tried again makes another token,
    which replaces the first."""
    row: AccountToken | Invite = await db.get_one(table, row_id)
    token = secrets.token_urlsafe(32)
    row.token_hash = hash_token(token)
    return token
