"""What is due among accounts. The minute sweep calls `due`."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import invites
from app.jobs import Job


async def due(db: AsyncSession) -> list[Job]:
    """Erases the address of each expired invite."""
    await invites.erase_expired(db)
    return []
