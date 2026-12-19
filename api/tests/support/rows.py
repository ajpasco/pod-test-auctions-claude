"""Reads every row of the app's tables, to show that nothing changed."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Base


async def every_row(db: AsyncSession) -> dict[str, list[tuple[object, ...]]]:
    await db.rollback()
    return {
        table.name: sorted(
            (tuple(row) for row in await db.execute(select(*table.columns))), key=repr
        )
        for table in Base.metadata.sorted_tables
    }
