"""The result of a payment."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.ops.errors import NotAvailable


async def settle(_db: AsyncSession, _order_id: int) -> None:
    """Asks Stripe about an order's payment and records the result (STR-44)."""
    raise NotAvailable
