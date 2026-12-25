"""Finding an account, and suspending or restoring one with a reason (REQ-11 AC1, AC5, AC6;
JRN-11)."""

from dataclasses import dataclass

from sqlalchemy import ColumnElement, func, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import actions
from app.admin.errors import AccountNotFound, OwnAccount
from app.auctions import cancelling
from app.db.models import Auction, Listing, User

PAGE_SIZE = 24


@dataclass(frozen=True)
class Row:
    id: int
    display_name: str
    email: str
    is_suspended: bool


@dataclass(frozen=True)
class Found:
    page: int
    pages: int
    accounts: list[Row]


async def find(db: AsyncSession, search: str, page: int) -> Found:
    """Accounts whose display name or email holds the search, in any case, by name. No search lists
    them all. Deleted accounts have neither, so they are left out. A page past the end is the last
    one."""
    matches = (User.deleted_at.is_(None), User.email.is_not(None), _matching(search))
    total = await db.scalar(select(func.count()).select_from(User).where(*matches))
    pages = max(1, -(-(total or 0) // PAGE_SIZE))
    page = min(page, pages)
    users = await db.scalars(
        select(User)
        .where(*matches)
        .order_by(func.lower(User.display_name), User.id)
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    )
    return Found(page, pages, [_row(user) for user in users])


async def suspend(db: AsyncSession, admin_id: int, account_id: int, reason: str) -> Row:
    """Suspends the account, cancels its Scheduled auctions and records the reason in the admin
    log, and commits. Its accepted bids and Live auctions are left as they are (REQ-11 AC6).
    Suspending it again changes nothing. Raises OwnAccount for the admin's own account and
    AccountNotFound for an unknown or deleted one."""
    if account_id == admin_id:
        raise OwnAccount
    user = await _locked(db, account_id)
    if user.suspended_at is None:
        user.suspended_at = func.now()
        scheduled = await db.scalars(
            select(Auction.id)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.seller_id == account_id, Auction.status == "scheduled")
            .order_by(Auction.id)
        )
        for auction_id in scheduled.all():
            # The public log says an admin cancelled it, and never why (REQ-11 AC4, D-22).
            await cancelling.cancel(db, auction_id, reason=reason)
        await actions.record(db, admin_id, "suspend", user_id=account_id, reason=reason)
    await db.commit()
    return await _reread(db, account_id)


async def restore(db: AsyncSession, admin_id: int, account_id: int, reason: str) -> Row:
    """Lets the account bid, sell, rate and invite again, records the reason, and commits. What
    the suspension cancelled stays cancelled. Restoring an account that is not suspended changes
    nothing. Raises AccountNotFound for an unknown or deleted one."""
    user = await _locked(db, account_id)
    if user.suspended_at is not None:
        user.suspended_at = None
        await actions.record(db, admin_id, "restore", user_id=account_id, reason=reason)
    await db.commit()
    return await _reread(db, account_id)


async def _locked(db: AsyncSession, account_id: int) -> User:
    """The account, held until the commit. A full lock, so that a bid waiting for its key share
    reads the suspension once it gets it (BUG-85), and two admins at once change it once."""
    user = await db.scalar(
        select(User)
        .where(User.id == account_id, User.deleted_at.is_(None))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if user is None or user.email is None:
        raise AccountNotFound
    return user


async def _reread(db: AsyncSession, account_id: int) -> Row:
    user = await db.get_one(User, account_id, populate_existing=True)
    return _row(user)


def _row(user: User) -> Row:
    return Row(
        id=user.id,
        display_name=user.display_name or "",
        email=user.email or "",
        is_suspended=user.suspended_at is not None,
    )


def _matching(search: str) -> ColumnElement[bool]:
    text = search.strip()
    if not text:
        return true()
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{escaped}%"
    return or_(
        User.display_name.ilike(pattern, escape="\\"),
        User.email.ilike(pattern, escape="\\"),
    )
