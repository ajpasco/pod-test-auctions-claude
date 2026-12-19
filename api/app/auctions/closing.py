"""Closing an auction at its end."""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


async def close_due(_sessions: async_sessionmaker[AsyncSession]) -> None:
    """Closes each live auction whose end has passed, each in its own transaction (STR-32). The worker calls this every 250 ms."""
