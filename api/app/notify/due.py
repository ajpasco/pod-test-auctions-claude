"""What is due to be sent. The minute sweep calls `due`."""

import logging
from datetime import timedelta

from sqlalchemy import ColumnElement, func, literal, or_, select, union, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

# A module, not its names: opening imports bidding, which imports this module.
from app.auctions import opening
from app.db.models import Auction, AuctionBidder, Notification, Watch
from app.jobs import Job
from app.notify import queue

# A claim this old with no result is never going to get one.
STUCK_AFTER = timedelta(minutes=10)
# A lot with this long or less left gets its ending-soon emails (REQ-7 AC2).
ENDING_SOON = timedelta(hours=1)

log = logging.getLogger(__name__)

_unfinished = (Notification.sent_at.is_(None), Notification.skipped_at.is_(None))


async def due(db: AsyncSession) -> list[Job]:
    """A send for each notification still waiting. Writes the ending-soon ones first."""
    await _report_stuck(db)
    await _add_ending_soon(db)
    waiting = await db.scalars(
        select(Notification.id)
        .where(*_unfinished, Notification.claimed_at.is_(None))
        .order_by(Notification.id)
    )
    return [queue.job(notification_id) for notification_id in waiting]


def _ending() -> tuple[ColumnElement[bool], ...]:
    """A live lot with an hour or less left, by the database's clock."""
    now = func.clock_timestamp()
    return (
        Auction.status == "live",
        Auction.ends_at > now,
        Auction.ends_at <= now + ENDING_SOON,
    )


async def ending_soon(db: AsyncSession, user_id: int, auction_id: int) -> Job | None:
    """The person's ending-soon row, written at once when they first watch or bid on a lot already
    in its last hour, as the sweep would write it (BUG-192). Its send, to start after the caller's
    commit, or None when the lot is not ending soon or the row is there already."""
    added = await db.scalar(
        insert(Notification)
        .from_select(
            ["user_id", "kind", "subject_id"],
            select(literal(user_id), literal("ending_soon"), Auction.id).where(
                Auction.id == auction_id, *_ending()
            ),
        )
        .on_conflict_do_nothing()
        .returning(Notification.id)
    )
    if added is None:
        return None
    await queue.tell(db, user_id)
    return queue.job(added)


async def _add_ending_soon(db: AsyncSession) -> None:
    """One row for each person who watches or bid on a live lot with an hour or less left. The
    auction is the subject, so a person who does both, or an end a late bid moves, adds no second.
    A lot that has ended gets none, and a row still waiting for it is skipped."""
    now = func.clock_timestamp()
    ending = _ending()
    watchers = select(Watch.user_id, Watch.auction_id).join(
        Auction, Auction.id == Watch.auction_id
    )
    bidders = select(AuctionBidder.user_id, AuctionBidder.auction_id).join(
        Auction, Auction.id == AuctionBidder.auction_id
    )
    people = union(
        watchers.where(*ending),
        bidders.where(
            *ending,
            AuctionBidder.bidder_number != opening.SELLER,
            AuctionBidder.user_id.is_not(None),
        ),
    ).subquery()
    added = await db.scalars(
        insert(Notification)
        .from_select(
            ["user_id", "kind", "subject_id"],
            select(people.c.user_id, literal("ending_soon"), people.c.auction_id),
        )
        .on_conflict_do_nothing()
        .returning(Notification.user_id)
    )
    for user_id in sorted({user_id for user_id in added if user_id is not None}):
        await queue.tell(db, user_id)
    ended = select(Auction.id).where(
        or_(Auction.status != "live", Auction.ends_at <= now)
    )
    await db.execute(
        update(Notification)
        .where(
            *_unfinished,
            Notification.kind == "ending_soon",
            Notification.claimed_at.is_(None),
            Notification.subject_id.in_(ended),
        )
        .values(skipped_at=now)
    )
    await db.commit()


async def _report_stuck(db: AsyncSession) -> None:
    """Tells Sentry, once, of each claim with no result. The email may have gone out, so it is
    never sent again."""
    stuck = await db.scalars(
        update(Notification)
        .where(
            *_unfinished,
            Notification.claimed_at < func.clock_timestamp() - STUCK_AFTER,
            Notification.stuck_reported_at.is_(None),
        )
        .values(stuck_reported_at=func.clock_timestamp())
        .returning(Notification.id)
    )
    found = sorted(stuck)
    await db.commit()
    if found:
        log.error(
            "it is not known if an email was sent, and it will not be resent. Search Postmark for"
            " its notification_id",
            extra={"fields": {"notification_ids": found}},
        )
