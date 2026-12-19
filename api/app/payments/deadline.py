"""Orders nobody paid in time."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.ops.errors import NotAvailable


async def close(_db: AsyncSession, _order_id: int) -> None:
    """Closes an order whose 48 hours have passed (STR-45)."""
    raise NotAvailable
