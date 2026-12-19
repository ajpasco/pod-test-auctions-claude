"""Sample ratings between the sample accounts."""

from sqlalchemy.ext.asyncio import AsyncSession


async def load(_db: AsyncSession) -> None:
    """Adds no rows until STR-46."""
