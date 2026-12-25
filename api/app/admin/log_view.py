"""Reads the admin log (REQ-11 AC3). Names are looked up at each reading, so an account deleted
since is "Deleted user"."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ColumnElement, and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.db.models import AdminAction, Invite, Listing, Rating, User

PAGE_SIZE = 24


@dataclass(frozen=True)
class Entry:
    id: int
    action: str
    admin_name: str
    created_at: datetime
    reason: str | None
    account_name: str | None
    lot_number: int | None
    invite_state: str | None
    invited_email: str | None


@dataclass(frozen=True)
class LogPage:
    page: int
    pages: int
    entries: list[Entry]


async def read(db: AsyncSession, page: int) -> LogPage:
    """One page of the log, newest first. A page past the end is the last one."""
    total = await db.scalar(select(func.count()).select_from(AdminAction)) or 0
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(page, pages)

    admin, account = aliased(User), aliased(User)
    # An expired invite keeps its address until the next sweep, so the time decides, not the sweep.
    waiting = and_(Invite.used_at.is_(None), Invite.expires_at > func.clock_timestamp())
    rows = await db.execute(
        select(
            AdminAction.id,
            AdminAction.action,
            _name(admin).label("admin_name"),
            AdminAction.created_at,
            AdminAction.reason,
            case(
                (account.id.is_not(None), _name(account)),
                # A rating loses its writer when their account is deleted (REQ-15 AC3).
                (AdminAction.rating_id.is_not(None), "Deleted user"),
            ).label("account_name"),
            Listing.lot_number,
            case(
                (AdminAction.action != "invite", None),
                (Invite.used_at.is_not(None), "used"),
                (waiting, "waiting"),
                else_="expired",
            ).label("invite_state"),
            case((waiting, Invite.email)).label("invited_email"),
        )
        .join(admin, admin.id == AdminAction.admin_id)
        .outerjoin(Invite, Invite.admin_action_id == AdminAction.id)
        .outerjoin(Listing, Listing.id == AdminAction.listing_id)
        .outerjoin(Rating, Rating.id == AdminAction.rating_id)
        .outerjoin(
            account,
            account.id
            == func.coalesce(AdminAction.user_id, Invite.new_user_id, Rating.rater_id),
        )
        .order_by(AdminAction.created_at.desc(), AdminAction.id.desc())
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    )
    return LogPage(page, pages, [Entry(**row) for row in rows.mappings()])


def _name(user: type[User]) -> ColumnElement[str]:
    return case(
        (user.deleted_at.is_(None), user.display_name),
        else_="Deleted user",
    )
