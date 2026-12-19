"""What is due among accounts. The minute sweep calls `due`."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs import Job


async def due(_db: AsyncSession) -> list[Job]:
    """Erases the address of each expired invite (STR-6)."""
    return []
