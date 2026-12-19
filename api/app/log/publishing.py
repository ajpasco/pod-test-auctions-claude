"""Copies of finished bid logs outside the app, on GitHub."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.ops.errors import NotAvailable


async def publish(_db: AsyncSession, _auction_id: int) -> None:
    """Commits one closed auction's log to the public repository (STR-37)."""
    raise NotAvailable
