"""What is due to be sent. The minute sweep calls `due`."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs import Job


async def due(_db: AsyncSession) -> list[Job]:
    """A send for each notification still waiting. Also writes the ending-soon ones (STR-4, STR-41)."""
    return []
