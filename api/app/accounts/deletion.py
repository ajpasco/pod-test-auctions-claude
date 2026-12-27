"""Deleting an account (REQ-15 AC2 to AC4).

The row stays, emptied, so listings and admin entries can show "Deleted user". The log is never
touched. What could tie one of the person's bidder numbers to them goes: the bidder links, their
notices, watches, links and sessions. Their orders point to one shared row instead, keeping their
amounts, and the ratings they wrote lose their writer.
"""

from sqlalchemy import ColumnElement, delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import (
    email_confirmation,
    password_reset,
    passwords,
    sessions,
    sign_in,
)
from app.accounts.errors import AccountUnsettled, WrongPassword
from app.auctions import cancelling
from app.auctions.errors import AuctionEnded, ListingHasBid
from app.db.models import (
    AccountToken,
    Auction,
    AuctionBidder,
    Listing,
    LiveTicket,
    Notification,
    Order,
    RateLimit,
    Rating,
    User,
    Watch,
)

# The seller's own number in each auction (`opening.SELLER`): bids come from 1 up.
_FIRST_BIDDER = 1


async def delete_account(db: AsyncSession, user: User, password: str) -> None:
    """Deletes the signed-in person's account and commits. Raises SignInPaused, WrongPassword, or
    AccountUnsettled naming what is left to settle, and then changes nothing but the count of
    wrong passwords."""
    user_id, password_hash = user.id, user.password_hash
    # A wrong password here is a wrong sign-in try for the email, and the pause stops this too.
    this_try = await sign_in.count_try(db, user.email or "")
    # This keeps the try and gives the connection back while the password is checked.
    await db.commit()
    if not await passwords.matches(password, password_hash):
        raise WrongPassword
    await sign_in.forget_try(db, this_try)
    await db.commit()
    # Their own bids, a sign-in and a password reset wait here until this commits, or got here
    # first. A reset that got here first has changed the hash, so the password is wrong now.
    locked = await db.scalar(
        select(User)
        .where(User.id == user_id, User.deleted_at.is_(None))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if locked is None or locked.password_hash != password_hash:
        await db.rollback()
        raise WrongPassword

    # Each auction's lock decides a bid at the same moment: it comes first and refuses this, or
    # finds the auction cancelled.
    listings_with_bids = 0
    for auction_id in await _open_auctions(db, user_id):
        try:
            await cancelling.cancel(db, auction_id)
        except ListingHasBid:
            listings_with_bids += 1
        except AuctionEnded:
            # Its end has passed with no bid, so it is closing unsold.
            pass
    unsettled = _unsettled(
        live_bids=await _live_bids(db, user_id),
        listings_with_bids=listings_with_bids,
        orders_to_pay=await _awaiting(db, Order.buyer_id == user_id),
        sales_awaiting=await _awaiting(db, Order.seller_id == user_id),
    )
    if unsettled:
        await db.rollback()
        raise AccountUnsettled(unsettled)

    await _unlink(db, user_id)
    await sign_in.end_pause(db, locked.email or "")
    await sessions.end_all(db, user_id)
    locked.email = None
    locked.display_name = None
    locked.password_hash = None
    locked.email_confirmed_at = None
    locked.is_admin = False
    locked.emails_off = []
    locked.notices_seen_id = None
    locked.deleted_at = func.clock_timestamp()
    await db.commit()


async def _open_auctions(db: AsyncSession, user_id: int) -> list[int]:
    """Their scheduled and live auctions, in one order so two deletions never lock in turn."""
    found = await db.scalars(
        select(Auction.id)
        .join(Listing, Listing.id == Auction.listing_id)
        .where(
            Listing.seller_id == user_id,
            Auction.status.in_(("scheduled", "live")),
        )
        .order_by(Auction.id)
    )
    return list(found)


async def _live_bids(db: AsyncSession, user_id: int) -> int:
    """The auctions not yet closed that they have bid in. One whose end has passed is still live
    until the worker closes it, and may yet make them its winner."""
    found = await db.scalar(
        select(func.count(AuctionBidder.auction_id.distinct()))
        .join(Auction, Auction.id == AuctionBidder.auction_id)
        .where(
            AuctionBidder.user_id == user_id,
            AuctionBidder.bidder_number >= _FIRST_BIDDER,
            Auction.status == "live",
        )
    )
    return found or 0


async def _awaiting(db: AsyncSession, side: ColumnElement[bool]) -> int:
    found = await db.scalar(
        select(func.count())
        .select_from(Order)
        .where(side, Order.status == "awaiting_payment")
    )
    return found or 0


def _unsettled(
    *, live_bids: int, listings_with_bids: int, orders_to_pay: int, sales_awaiting: int
) -> str | None:
    """The refusal's words, naming each thing left with its count, or None when all is settled."""
    parts = [
        _count(live_bids, "bid in a live auction", "bids in live auctions"),
        _count(listings_with_bids, "listing with bids", "listings with bids"),
        _count(orders_to_pay, "order to pay", "orders to pay"),
        _count(sales_awaiting, "sale awaiting payment", "sales awaiting payment"),
    ]
    named = [part for part in parts if part]
    if not named:
        return None
    listed = named[0] if len(named) == 1 else f"{', '.join(named[:-1])} and {named[-1]}"
    return f"You have {listed}. Come back when they're settled."


def _count(number: int, one: str, many: str) -> str | None:
    if number == 0:
        return None
    return f"{number} {one if number == 1 else many}"


async def _unlink(db: AsyncSession, user_id: int) -> None:
    """Leaves no row that leads from a bidder number to the account (REQ-15 AC3)."""
    shared = await _shared_row(db)
    await db.execute(
        update(Order).where(Order.buyer_id == user_id).values(buyer_id=shared)
    )
    await db.execute(
        update(Order).where(Order.seller_id == user_id).values(seller_id=shared)
    )
    await db.execute(
        update(Rating).where(Rating.rater_id == user_id).values(rater_id=None)
    )
    await db.execute(
        update(AuctionBidder)
        .where(AuctionBidder.user_id == user_id)
        .values(user_id=None)
    )
    # A notice still waiting is then never sent.
    await db.execute(delete(Notification).where(Notification.user_id == user_id))
    await db.execute(delete(AccountToken).where(AccountToken.user_id == user_id))
    await db.execute(delete(Watch).where(Watch.user_id == user_id))
    await db.execute(delete(LiveTicket).where(LiveTicket.user_id == user_id))
    await db.execute(
        delete(RateLimit).where(
            RateLimit.key.in_(
                [
                    f"{email_confirmation.KIND}:{user_id}",
                    f"{password_reset.KIND}:{user_id}",
                ]
            )
        )
    )


async def _shared_row(db: AsyncSession) -> int:
    """The ID of the one row that stands for every deleted account, made by the first deletion."""
    await db.execute(
        insert(User)
        .values(stands_for_deleted=True, deleted_at=func.clock_timestamp())
        .on_conflict_do_nothing(
            index_elements=[User.stands_for_deleted],
            index_where=text("stands_for_deleted"),
        )
    )
    return (
        await db.execute(select(User.id).where(User.stands_for_deleted))
    ).scalar_one()
