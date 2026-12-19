"""Sample auctions that have closed."""

from sqlalchemy.ext.asyncio import AsyncSession


async def load(_db: AsyncSession) -> None:
    """Adds no rows until STR-32."""
