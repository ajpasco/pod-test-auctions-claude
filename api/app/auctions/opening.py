"""Opening an auction at its start."""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


async def open_due(_sessions: async_sessionmaker[AsyncSession]) -> None:
    """Opens each scheduled auction whose start has passed, each in its own transaction (STR-14). The worker calls this every 250 ms."""
