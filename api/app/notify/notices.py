"""The bell's notices: a user's own notification rows of the kinds the bell lists (REQ-23).

The list, the red dot and the seen mark all use `_listed`, so a row the bell never shows, such as
a confirmation or reset email's, can neither light the dot nor keep it lit (REQ-23 AC6).
"""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ColumnElement, and_, case, exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, Bid, Listing, Notification, Order, User
from app.notify.messages import NOTICES

# The panel keeps the 20 newest (REQ-23 AC5).
NEWEST = 20


@dataclass(frozen=True)
class Notice:
    id: int
    kind: str
    lot_number: int
    text: str
    at: datetime


def _kinds(subject: str) -> list[str]:
    return [
        kind for kind, notice in NOTICES.items() if notice and notice.subject == subject
    ]


def _listed(user_id: int) -> ColumnElement[bool]:
    shown = [kind for kind, notice in NOTICES.items() if notice]
    return and_(Notification.user_id == user_id, Notification.kind.in_(shown))


async def newest(db: AsyncSession, user_id: int) -> list[Notice]:
    """The 20 newest, newest first, each resolved to its lot through the subject its email reads."""
    by_bid, by_order = _kinds("bid"), _kinds("order")
    auction_id = case(
        (Notification.kind.in_(by_bid), Bid.auction_id),
        (Notification.kind.in_(by_order), Order.auction_id),
        else_=Notification.subject_id,
    )
    rows = await db.execute(
        select(
            Notification.id,
            Notification.kind,
            Notification.created_at,
            Listing.lot_number,
            Listing.title,
            Listing.seller_id,
        )
        .outerjoin(
            Bid,
            and_(Notification.kind.in_(by_bid), Bid.id == Notification.subject_id),
        )
        .outerjoin(
            Order,
            and_(Notification.kind.in_(by_order), Order.id == Notification.subject_id),
        )
        .join(Auction, Auction.id == auction_id)
        .join(Listing, Listing.id == Auction.listing_id)
        .where(_listed(user_id))
        .order_by(Notification.id.desc())
        .limit(NEWEST)
    )
    found = []
    for row in rows:
        notice = NOTICES[row.kind]
        # A published listing always has its lot number and title.
        if notice is None or row.lot_number is None or row.title is None:
            continue
        found.append(
            Notice(
                id=row.id,
                kind=row.kind,
                lot_number=row.lot_number,
                text=notice.says(row.title, row.seller_id == user_id),
                at=row.created_at,
            )
        )
    return found


async def has_new(db: AsyncSession, user_id: int) -> bool:
    """Whether a listed notice is newer than the newest one the panel has shown."""
    seen = select(User.notices_seen_id).where(User.id == user_id).scalar_subquery()
    return bool(
        await db.scalar(
            select(
                exists().where(
                    _listed(user_id), Notification.id > func.coalesce(seen, 0)
                )
            )
        )
    )


async def mark_seen(db: AsyncSession, user_id: int, notice_id: int) -> None:
    """Marks as seen every notice up to `notice_id`, and commits. The mark only moves forward, and
    never past the user's own newest listed notice, whatever ID is given."""
    own_newest = select(func.max(Notification.id)).where(_listed(user_id))
    upto = func.least(notice_id, func.coalesce(own_newest.scalar_subquery(), 0))
    await db.execute(
        update(User)
        .where(User.id == user_id)
        .values(
            notices_seen_id=func.nullif(func.greatest(User.notices_seen_id, upto), 0)
        )
    )
    await db.commit()
