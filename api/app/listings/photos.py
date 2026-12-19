"""The photos of a listing."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.ops.errors import NotAvailable


async def check(_db: AsyncSession, _photo_id: int) -> None:
    """Checks an uploaded photo and makes its resized copies (STR-10)."""
    raise NotAvailable
