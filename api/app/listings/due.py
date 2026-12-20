"""What is due among listings. The minute sweep calls `due`."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs import Job
from app.listings import photos


async def due(db: AsyncSession) -> list[Job]:
    """A check for each photo still waiting for one."""
    return await photos.unchecked(db)
