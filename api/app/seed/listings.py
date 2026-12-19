"""Sample listings: the mockup's live lots and a scheduled one."""

from sqlalchemy.ext.asyncio import AsyncSession


async def load(_db: AsyncSession) -> None:
    """Adds no rows until STR-14."""
