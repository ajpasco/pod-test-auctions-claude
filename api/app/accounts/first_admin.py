"""The account that can invite everyone else."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.errors import NameTaken
from app.accounts.names import check_display_name
from app.db.models import User


async def make_first_admin(db: AsyncSession, email: str, name: str) -> bool:
    """Makes a confirmed admin with no password. Returns False, changing nothing, if the email
    already has an account."""
    if await db.scalar(select(User.id).where(func.lower(User.email) == email.lower())):
        return False
    db.add(
        User(
            email=email,
            display_name=check_display_name(name),
            email_confirmed_at=func.now(),
            is_admin=True,
        )
    )
    try:
        await db.commit()
    except IntegrityError as error:
        raise NameTaken from error
    return True
