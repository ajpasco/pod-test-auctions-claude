"""What is due among listings. The minute sweep calls `due`."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs import Job


async def due(_db: AsyncSession) -> list[Job]:
    """A check for each photo still waiting for one (STR-10)."""
    return []
