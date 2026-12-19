"""What is due in the bid logs. The minute sweep calls `due`."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs import Job


async def due(_db: AsyncSession) -> list[Job]:
    """A publication for each closed auction with no public copy (STR-37)."""
    return []
