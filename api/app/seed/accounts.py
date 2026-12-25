"""Sample accounts. The admin has a command of its own, `bin/sample-admin`."""

import asyncio

from sqlalchemy import func, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.passwords import hash_password
from app.db.engine import make_engine, make_sessions
from app.db.models import User
from app.settings import get_settings

# Every sample account has this password. README.md gives it, and only local mode loads them.
PASSWORD = "sample-password"  # noqa: S105
# A bidder, the mockup's sellers, and an account with nothing to settle, to delete (STR-51).
ACCOUNTS = {
    "priya@example.com": "Priya Raman",
    "rowan@example.com": "Rowan Ashby",
    "theo@example.com": "Theo Lindqvist",
    "maximiliana.f@example.com": "Maximiliana Featherstonehaugh",
    "garage@example.com": "Stuttgart Garage",
}
ADMIN = ("admin@example.com", "Dana Whitfield")


async def load(db: AsyncSession) -> None:
    for email, name in ACCOUNTS.items():
        await _add(db, email, name)


async def _add(db: AsyncSession, email: str, name: str, is_admin: bool = False) -> None:
    password_hash = await asyncio.to_thread(hash_password, PASSWORD)
    account = insert(User).values(
        email=email,
        display_name=name,
        password_hash=password_hash,
        email_confirmed_at=func.now(),
        is_admin=is_admin,
    )
    await db.execute(account.on_conflict_do_nothing())
    # One made earlier, with no password.
    await db.execute(
        update(User)
        .where(func.lower(User.email) == email, User.password_hash.is_(None))
        .values(password_hash=password_hash)
    )


async def main() -> None:
    settings = get_settings()
    settings.refuse_outside_local("The sample admin")
    engine = make_engine(settings.database_url.get_secret_value())
    try:
        async with make_sessions(engine)() as db:
            await _add(db, *ADMIN, is_admin=True)
            await db.commit()
    finally:
        await engine.dispose()
    print(f"The sample admin is {ADMIN[0]}.")


if __name__ == "__main__":
    asyncio.run(main())
