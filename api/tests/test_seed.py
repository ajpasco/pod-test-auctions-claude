import os

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from tests.support.accounts import add_user
from tests.support.servers import run

pytestmark = pytest.mark.anyio

SEED = (
    "uv",
    "run",
    "--directory",
    "api",
    "python",
    "-m",
    "app.seed",
)


def seed(*arguments: str) -> tuple[int, str]:
    done = run(*SEED, *arguments, env=dict(os.environ))
    return done.returncode, done.stdout + done.stderr


async def rows(db: AsyncSession) -> list[tuple[object, ...]]:
    await db.rollback()
    found = await db.execute(select(*User.__table__.columns).order_by(User.id))
    return [tuple(row) for row in found]


async def test_seed_makes_the_first_admin_once(db: AsyncSession) -> None:
    assert seed("--name", "Dana Whitfield")[0] == 0
    admin = (await db.scalars(select(User))).one()
    assert admin.email == os.environ["ADMIN_EMAIL"]
    assert admin.display_name == "Dana Whitfield"
    assert admin.is_admin
    assert admin.email_confirmed_at is not None
    assert admin.password_hash is None

    before = await rows(db)
    assert seed("--name", "Someone Else")[0] == 0
    assert await rows(db) == before


async def test_seed_needs_a_name_the_app_would_accept(db: AsyncSession) -> None:
    assert seed()[0] != 0
    for name in ("", "D", "D" * 31, "dana@example.com"):
        code, output = seed("--name", name)
        assert code != 0
        assert "Use 2 to 30 letters, numbers or spaces." in output
    assert await rows(db) == []


async def test_seed_refuses_a_name_already_taken(db: AsyncSession) -> None:
    await add_user(db, "Dana Whitfield")
    code, output = seed("--name", "dana whitfield")
    assert code != 0
    assert "That name is taken. Try another." in output


async def test_sample_data_is_the_same_after_a_second_run(db: AsyncSession) -> None:
    env = dict(os.environ)
    assert run("bin/sample-data", env=env).returncode == 0
    before = await rows(db)
    # The four sample accounts, and Ines, who bid on the closed Technics sale.
    assert len(before) == 5
    assert run("bin/sample-data", env=env).returncode == 0
    assert await rows(db) == before
    assert (
        await db.scalar(select(func.count()).select_from(User).where(User.is_admin))
        == 0
    )
