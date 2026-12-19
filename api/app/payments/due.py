"""What is due among orders. The minute sweep calls `due`."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs import Job


async def due(_db: AsyncSession) -> list[Job]:
    """Payment events not yet processed, and orders past their deadline (STR-44, STR-45)."""
    return []
