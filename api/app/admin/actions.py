"""Writes the admin log. A line points to what was acted on and never holds a name or an email."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AdminAction


async def record(
    db: AsyncSession,
    admin_id: int,
    action: str,
    *,
    listing_id: int | None = None,
    user_id: int | None = None,
    rating_id: int | None = None,
    reason: str | None = None,
) -> int:
    """Adds one line, in the transaction that does what it records, and returns its ID. The reason
    is kept as typed, and only admins read it (REQ-11 AC3, AC4)."""
    line = AdminAction(
        admin_id=admin_id,
        action=action,
        listing_id=listing_id,
        user_id=user_id,
        rating_id=rating_id,
        reason=reason,
    )
    db.add(line)
    await db.flush()
    return line.id
