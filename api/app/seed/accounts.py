"""Sample accounts."""

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User

ACCOUNTS = {
    "priya@example.com": "Priya Raman",
    "theo@example.com": "Theo Lind",
}


async def load(db: AsyncSession) -> None:
    for email, name in ACCOUNTS.items():
        account = insert(User).values(
            email=email, display_name=name, email_confirmed_at=func.now()
        )
        await db.execute(account.on_conflict_do_nothing())
