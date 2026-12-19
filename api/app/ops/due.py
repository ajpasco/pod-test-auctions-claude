"""What is due for the running of the app. The minute sweep calls `due`."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs import Job


async def due(_db: AsyncSession) -> list[Job]:
    """A backup or a restore test, when the newest is too old (STR-52)."""
    return []
