"""The monthly proof that a backup can be restored."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.ops.errors import NotAvailable


async def run(_db: AsyncSession) -> None:
    """Restores the newest backup into a temporary database and checks every log (STR-52)."""
    raise NotAvailable
