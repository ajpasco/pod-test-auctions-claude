"""Which optional emails a person gets (REQ-7 AC4)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User

# Each is the name of a kind of email, in `app/notify/messages/`. Every other kind is always sent.
OPTIONAL = (
    "outbid",
    "ending_soon",
    "lost",
    "unsold",
    "payment_received",
    "order_unpaid",
)


def chosen(user: User) -> dict[str, bool]:
    """Each optional kind, and whether it is on."""
    return {kind: kind not in user.emails_off for kind in OPTIONAL}


async def save(db: AsyncSession, user: User, choices: dict[str, bool]) -> None:
    """Keeps every choice at once. An email still waiting follows it too."""
    user.emails_off = [kind for kind in OPTIONAL if not choices[kind]]
    await db.commit()
