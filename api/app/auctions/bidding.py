"""Accepting a maximum bid."""

import json
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts.errors import AccountSuspended, NotSignedIn
from app.auctions import extension, opening
from app.auctions.clock import db_now, in_ms
from app.auctions.errors import (
    AuctionCancelled,
    AuctionEnded,
    AuctionNotFound,
    BiddingNotOpen,
    LimitReached,
    ListingHasGaps,
    MaximumAlreadyHighest,
    MaximumOutOfRange,
    OwnListing,
    TooManyBids,
)
from app.auctions.price import Maximum, lowest_next, standing
from app.db.models import Auction, AuctionBidder, Bid, BidSeal, Listing, User
from app.jobs import Job
from app.log import entries, seals
from app.log.fingerprints import receipt_code
from app.notify import due, queue
from app.settings import get_settings

HIGHEST_CENTS = 1_000_000_00
# An account's bids in any window of this length, on all lots together.
LIMIT, WINDOW = 20, timedelta(seconds=60)
# The PostgreSQL channel that tells each copy of the API which auction has changed.
CHANNEL = "auction_events"


@dataclass(frozen=True)
class Receipt:
    """What the bidder is told about an accepted bid, as things stood just after it."""

    bid_number: int
    receipt_code: str
    maximum_cents: int
    price_cents: int
    bid_count: int
    is_leading: bool
    ends_at: datetime
    extended: bool
    # The email to the bidder this bid passed, to start after the commit (STR-41).
    outbid: Job | None = field(default=None, compare=False)
    # The bidder's own ending-soon email, when this first bid came in the lot's last hour (BUG-192).
    ending_soon: Job | None = field(default=None, compare=False)


async def place(
    db: AsyncSession,
    auction_id: int,
    user_id: int,
    maximum_cents: int,
    client_token: UUID,
) -> Receipt:
    """Accepts a maximum, or raises the refusal that says why not. A token this person has used in
    this auction gives its first receipt again. The caller commits."""
    # One account's bids go one at a time, whichever lots they are on, so that their count is right.
    # A deletion holds the row until it commits, and then this finds no account (REQ-15 AC3).
    # A suspension holds the row too, so a bid that waited for it reads it here (BUG-85).
    found = (
        await db.execute(
            select(User.id, User.suspended_at)
            .where(User.id == user_id, User.deleted_at.is_(None))
            .with_for_update(key_share=True)
        )
    ).one_or_none()
    if found is None:
        raise NotSignedIn
    if found.suspended_at is not None:
        raise AccountSuspended
    auction, starting_price = await _locked(db, auction_id)
    # Read after the wait for the lock, which can outlast the auction.
    now = await db_now(db)
    number = await db.scalar(
        select(AuctionBidder.bidder_number).where(
            AuctionBidder.auction_id == auction_id, AuctionBidder.user_id == user_id
        )
    )
    if number == opening.SELLER:
        raise OwnListing
    if number is not None and (
        earlier := await db.scalar(
            select(Bid).where(
                Bid.auction_id == auction_id,
                Bid.bidder_number == number,
                Bid.client_token == client_token,
            )
        )
    ):
        until_then = await highest_maximums(db, auction_id, earlier.sequence)
        ends_at, extended = await extension.as_of_bid(db, auction, earlier.sequence)
        return _receipt(earlier, until_then, starting_price, ends_at, extended)

    if auction.status == "scheduled":
        raise BiddingNotOpen
    if auction.status == "cancelled":
        raise AuctionCancelled
    if auction.status != "live" or now >= auction.ends_at:
        raise AuctionEnded
    await _check_pace(db, user_id, now)
    maximums = await highest_maximums(db, auction_id, auction.bid_count)
    _check_maximum(maximums, starting_price, number, maximum_cents)

    if number is None:
        number = await _add_bidder(db, auction_id, user_id)
    passed = standing(maximums, starting_price).leader if maximums else None
    maximums.append(Maximum(number, maximum_cents))
    result = standing(maximums, starting_price)
    auction.current_price_cents = result.price_cents
    auction.bid_count += 1
    # Written before the log entry, which makes the log's check of the lock a quick one.
    await db.flush()
    salt = seals.new_salt()
    entry = await entries.add(
        db,
        auction_id,
        "bid",
        {
            "bid": auction.bid_count,
            "bidder": number,
            "time": in_ms(now),
            "seal": seals.seal(maximum_cents, salt),
        },
    )
    bid = Bid(
        auction_id=auction_id,
        bidder_number=number,
        maximum_cents=maximum_cents,
        sequence=auction.bid_count,
        client_token=client_token,
        receipt_code=receipt_code(auction.bid_count, entry.fingerprint),
        accepted_at=now,
    )
    db.add(bid)
    await db.flush()
    encrypted = seals.encrypt_salt(salt, get_settings().seal_key)
    db.add(BidSeal(bid_id=bid.id, encrypted_salt=encrypted))
    outbid = None
    if result.leader == number:
        if passed is not None and passed != number:
            outbid = await _outbid(db, auction, passed)
        auction.leading_bid_id = bid.id
    await db.flush()
    extended = await extension.extend(db, auction, now)
    ending_soon = await due.ending_soon(db, user_id, auction_id)
    # PostgreSQL sends it when the transaction commits, and never if it does not.
    notice = json.dumps({"auction_id": auction_id})
    await db.execute(select(func.pg_notify(CHANNEL, notice)))
    receipt = _receipt(bid, maximums, starting_price, auction.ends_at, extended)
    return replace(receipt, outbid=outbid, ending_soon=ending_soon)


async def _outbid(db: AsyncSession, auction: Auction, passed: int) -> Job | None:
    """Asks for the outbid email to the bidder who led until now. Its subject is the bid that led,
    so each time they are passed is one email. A bid outbid at once gets none: its receipt says so."""
    user_id = await db.scalar(
        select(AuctionBidder.user_id).where(
            AuctionBidder.auction_id == auction.id,
            AuctionBidder.bidder_number == passed,
        )
    )
    if user_id is None or auction.leading_bid_id is None:
        return None
    return await queue.add(db, "outbid", auction.leading_bid_id, user_id=user_id)


async def _locked(db: AsyncSession, auction_id: int) -> tuple[Auction, int]:
    """The auction, locked until the caller commits, and its starting price."""
    auction = await db.scalar(
        select(Auction)
        .where(Auction.id == auction_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if auction is None:
        raise AuctionNotFound
    # Its own statement, after the lock, so it sees an edit that held the lock first (STR-22).
    starting_price = await db.scalar(
        select(Listing.starting_price_cents).where(Listing.id == auction.listing_id)
    )
    if starting_price is None:
        raise ListingHasGaps
    return auction, starting_price


async def _check_pace(db: AsyncSession, user_id: int, now: datetime) -> None:
    """Counts the account's accepted bids themselves, so refused ones and retries cost nothing."""
    recent = await db.scalar(
        select(func.count())
        .select_from(Bid)
        .join(
            AuctionBidder,
            (AuctionBidder.auction_id == Bid.auction_id)
            & (AuctionBidder.bidder_number == Bid.bidder_number),
        )
        .where(AuctionBidder.user_id == user_id, Bid.accepted_at > now - WINDOW)
    )
    if recent is not None and recent >= LIMIT:
        raise TooManyBids


async def highest_maximums(
    db: AsyncSession, auction_id: int, last_sequence: int
) -> list[Maximum]:
    """Each bidder's highest maximum up to a bid, in the order they were accepted. No one can lower
    or repeat theirs, so a bidder's highest is also their latest."""
    rows = await db.execute(
        select(Bid.bidder_number, func.max(Bid.maximum_cents))
        .where(Bid.auction_id == auction_id, Bid.sequence <= last_sequence)
        .group_by(Bid.bidder_number)
        .order_by(func.max(Bid.sequence))
    )
    return [Maximum(bidder, maximum) for bidder, maximum in rows]


def _check_maximum(
    maximums: list[Maximum],
    starting_price_cents: int,
    bidder: int | None,
    maximum_cents: int,
) -> None:
    if (
        maximums
        and standing(maximums, starting_price_cents).leader == bidder
        and Maximum(bidder, HIGHEST_CENTS) in maximums
    ):
        raise MaximumAlreadyHighest
    lowest = lowest_next(maximums, starting_price_cents, bidder)
    if lowest > HIGHEST_CENTS:
        raise LimitReached
    if not lowest <= maximum_cents <= HIGHEST_CENTS:
        raise MaximumOutOfRange(f"Enter {dollars(lowest)} to {dollars(HIGHEST_CENTS)}.")


def dollars(cents: int) -> str:
    """$1,234.50, and $129,500 when there are no cents (REQ-13 AC1)."""
    return f"${cents // 100:,}" + (f".{cents % 100:02}" if cents % 100 else "")


async def _add_bidder(db: AsyncSession, auction_id: int, user_id: int) -> int:
    """Gives the person the auction's next number. The seller has 0, so bidders count from 1."""
    last = await db.scalar(
        select(func.max(AuctionBidder.bidder_number)).where(
            AuctionBidder.auction_id == auction_id
        )
    )
    number = (last or opening.SELLER) + 1
    db.add(AuctionBidder(auction_id=auction_id, bidder_number=number, user_id=user_id))
    await db.flush()
    return number


def _receipt(
    bid: Bid,
    maximums: list[Maximum],
    starting_price_cents: int,
    ends_at: datetime,
    extended: bool,
) -> Receipt:
    """`maximums` are those up to and including the bid; `ends_at` is the end just after it."""
    result = standing(maximums, starting_price_cents)
    return Receipt(
        bid_number=bid.sequence,
        receipt_code=bid.receipt_code,
        maximum_cents=bid.maximum_cents,
        price_cents=result.price_cents,
        bid_count=bid.sequence,
        is_leading=result.leader == bid.bidder_number,
        ends_at=ends_at,
        extended=extended,
    )
