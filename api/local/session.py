"""Signs a sample account in without a password: `bin/sample-session priya@example.com`.

Prints the value for the `lotline_session` cookie."""

import asyncio
import secrets
import sys
from datetime import timedelta

from sqlalchemy import func, select

from app.accounts.sessions import hash_token
from app.db.engine import make_engine, make_sessions
from app.db.models import Session, User
from app.settings import DatabaseSettings, load


async def main(email: str) -> str:
    settings = load(DatabaseSettings)
    settings.refuse_outside_local("This command")
    token = secrets.token_urlsafe(32)
    engine = make_engine(settings.database_url.get_secret_value())
    try:
        async with make_sessions(engine)() as db:
            user_id = await db.scalar(select(User.id).where(User.email == email))
            if user_id is None:
                raise SystemExit(
                    f"There is no account for {email}. Run bin/sample-data first."
                )
            db.add(
                Session(
                    token_hash=hash_token(token),
                    user_id=user_id,
                    expires_at=func.now() + timedelta(days=30),
                )
            )
            await db.commit()
    finally:
        await engine.dispose()
    return token


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: bin/sample-session <email>")
    print(asyncio.run(main(sys.argv[1])))
