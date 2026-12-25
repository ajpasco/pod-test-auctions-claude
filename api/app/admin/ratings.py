"""An account's ratings with their writers, for an admin, and removing an abusive one with a reason
(REQ-9 AC2, AC3, REQ-11 AC1, AC3, D-24; JRN-11)."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.profiles import as_seller, received_as_seller
from app.admin import actions
from app.admin.errors import AccountNotFound, RatingNotFound
from app.db.models import Rating, User

# As many as the profile shows comments (REQ-9 AC2).
PAGE_SIZE = 20


@dataclass(frozen=True)
class Row:
    id: int
    # None once the writer deleted their account (REQ-15 AC3).
    writer_name: str | None
    stars: int
    comment: str | None
    created_at: datetime


@dataclass(frozen=True)
class Found:
    page: int
    pages: int
    ratings: list[Row]


async def of_account(db: AsyncSession, account_id: int, page: int) -> Found:
    """Every rating the profile counts, newest first, with or without a comment, each with its
    writer: only admins see who wrote one, to judge one reported as abusive (D-24). A page past the
    end is the last one. Raises AccountNotFound for an unknown or deleted account."""
    account = await db.get(User, account_id)
    if account is None or account.deleted_at is not None:
        raise AccountNotFound
    shown = received_as_seller(account_id)
    total = await db.scalar(
        as_seller(select(func.count()).select_from(Rating)).where(*shown)
    )
    pages = max(1, -(-(total or 0) // PAGE_SIZE))
    page = min(page, pages)
    rows = await db.execute(
        as_seller(select(Rating, User.display_name))
        .outerjoin(User, User.id == Rating.rater_id)
        .where(*shown)
        .order_by(Rating.created_at.desc(), Rating.id.desc())
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    )
    return Found(
        page,
        pages,
        [
            Row(
                id=rating.id,
                writer_name=writer,
                stars=rating.stars,
                comment=rating.comment,
                created_at=rating.created_at,
            )
            for rating, writer in rows.tuples()
        ],
    )


async def remove(db: AsyncSession, admin_id: int, rating_id: int, reason: str) -> None:
    """Takes the rating off the profile, its count and its average, records the reason in the
    admin log and commits. The row stays, so its writer still cannot rate that order again
    (REQ-9 AC3). Removing it again changes nothing. Raises RatingNotFound for an unknown ID."""
    rating = await db.scalar(
        select(Rating)
        .where(Rating.id == rating_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if rating is None:
        raise RatingNotFound
    if rating.removed_by_id is None:
        rating.removed_by_id = admin_id
        await actions.record(
            db, admin_id, "remove_rating", rating_id=rating_id, reason=reason
        )
    await db.commit()
