"""Writes the admin log. A line points to what was acted on and never holds a name or an email."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AdminAction


async def record(db: AsyncSession, admin_id: int, action: str) -> int:
    """Adds one line, in the transaction that does what it records, and returns its ID."""
    line = AdminAction(admin_id=admin_id, action=action)
    db.add(line)
    await db.flush()
    return line.id
