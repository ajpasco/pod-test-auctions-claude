"""Runs the migrations against DATABASE_URL."""

import asyncio

from alembic import context
from sqlalchemy import Connection

from app.db.engine import make_engine
from app.db.models import Base
from app.settings import DatabaseSettings, load


def is_ours(
    _object: object, name: str | None, kind: str, _reflected: bool, _to: object
) -> bool:
    """Leaves Procrastinate's tables out of `alembic check` and autogenerate."""
    return kind != "table" or name in Base.metadata.tables


def migrate(connection: Connection) -> None:
    context.configure(
        connection=connection, target_metadata=Base.metadata, include_object=is_ours
    )
    with context.begin_transaction():
        context.run_migrations()


async def main() -> None:
    engine = make_engine(load(DatabaseSettings).database_url.get_secret_value())
    async with engine.connect() as connection:
        await connection.run_sync(migrate)
    await engine.dispose()


asyncio.run(main())
