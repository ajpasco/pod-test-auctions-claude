"""Sends emails through Postmark, each once."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.ops.errors import NotAvailable


async def send(_db: AsyncSession, _notification_id: int) -> None:
    """Sends one notification, unless it was already sent (STR-4)."""
    raise NotAvailable
