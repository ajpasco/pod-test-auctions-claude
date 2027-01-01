"""The tables. No business rules."""

from datetime import datetime, timedelta
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy import (
    ARRAY,
    BigInteger,
    CheckConstraint,
    Computed,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Interval,
    Sequence,
    SmallInteger,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map: ClassVar = {
        int: BigInteger,
        str: Text,
        datetime: DateTime(timezone=True),
    }


class User(Base):
    """An account. Deleting one clears the personal fields and keeps the row."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    email: Mapped[str | None]
    display_name: Mapped[str | None]
    password_hash: Mapped[str | None]
    email_confirmed_at: Mapped[datetime | None]
    is_admin: Mapped[bool] = mapped_column(server_default=false())
    suspended_at: Mapped[datetime | None]
    # The kinds of email this person has turned off.
    emails_off: Mapped[list[str]] = mapped_column(
        ARRAY(Text), server_default=text("'{}'")
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    deleted_at: Mapped[datetime | None]
    # The one row that every deleted account's orders point to, so none leads back to its account.
    stands_for_deleted: Mapped[bool] = mapped_column(server_default=false())
    # The newest notice the bell's panel has shown, empty until the first (REQ-23 AC6). No key:
    # the rows it names may go.
    notices_seen_id: Mapped[int | None]


Index("users_email_key", func.lower(User.email), unique=True)
Index(
    "users_stands_for_deleted_key",
    User.stands_for_deleted,
    unique=True,
    postgresql_where=User.stands_for_deleted,
)
Index("users_display_name_key", func.lower(User.display_name), unique=True)


class Session(Base):
    """A signed-in browser. Only the hash of its token is stored."""

    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime]


class WorkerHeartbeat(Base):
    """When each worker was last seen, and whether its silence has been reported."""

    __tablename__ = "worker_heartbeats"

    worker: Mapped[str] = mapped_column(primary_key=True)
    last_seen_at: Mapped[datetime]
    stale_reported_at: Mapped[datetime | None]


class OpsRun(Base):
    """One backup or restore test."""

    __tablename__ = "ops_runs"
    __table_args__ = (
        CheckConstraint("kind IN ('backup', 'restore_test')", "ops_runs_kind_check"),
        CheckConstraint("result IN ('passed', 'failed')", "ops_runs_result_check"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    kind: Mapped[str]
    started_at: Mapped[datetime]
    finished_at: Mapped[datetime | None]
    result: Mapped[str | None]
    stored_file: Mapped[str | None]
    # When the sweep told the team that nothing newer has passed (STR-52).
    overdue_reported_at: Mapped[datetime | None]


class AccountToken(Base):
    """A link that confirms an email or resets a password. The task that sends its email makes the
    token, so the hash is empty until then."""

    __tablename__ = "account_tokens"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('confirm_email', 'reset_password')", "account_tokens_kind_check"
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    kind: Mapped[str]
    token_hash: Mapped[str | None] = mapped_column(unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]


class Listing(Base):
    """An item for sale. A draft can have gaps and is private to its seller. Once published, its
    auction's row says whether it is scheduled, live, sold, unsold or cancelled."""

    __tablename__ = "listings"
    __table_args__ = (
        CheckConstraint("status IN ('draft', 'published')", "listings_status_check"),
        CheckConstraint(
            "status = 'draft' OR num_nulls(lot_number, title, description, category, location,"
            " starting_price_cents, length_days, published_at) = 0",
            "listings_published_check",
        ),
        Index("listings_search_vector_idx", "search_vector", postgresql_using="gin"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    # Given when the listing is published, from LOT_NUMBERS.
    lot_number: Mapped[int | None] = mapped_column(unique=True)
    title: Mapped[str | None]
    description: Mapped[str | None]
    category: Mapped[str | None] = mapped_column(index=True)
    location: Mapped[str | None]
    starting_price_cents: Mapped[int | None]
    length_days: Mapped[int | None]
    # The time the seller set. Empty means now.
    starts_at: Mapped[datetime | None]
    status: Mapped[str] = mapped_column(server_default="draft")
    search_vector: Mapped[Any] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('english'::regconfig, coalesce(title, '') || ' ' ||"
            " coalesce(description, '') || ' ' || coalesce(category, '') || ' ' ||"
            " coalesce(location, ''))",
            persisted=True,
        ),
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    published_at: Mapped[datetime | None]


class ListingCategoryBefore(Base):
    """The category a listing had before the seven of REQ-28 AC6. Written once by the category
    revision, so that its downgrade can put each listing back. Dropped two releases later."""

    __tablename__ = "listing_category_before"

    listing_id: Mapped[int] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), primary_key=True
    )
    category: Mapped[str]


# Lots below 2001 are left for the sample data.
LOT_NUMBERS = Sequence("lot_numbers", start=2001, metadata=Base.metadata)


class ListingPhoto(Base):
    """A photo of a listing. Unchecked until `checked_at` is set. Checked with no resized keys
    means it was refused."""

    __tablename__ = "listing_photos"
    __table_args__ = (
        UniqueConstraint("listing_id", "position"),
        CheckConstraint(
            "num_nulls(small_key, medium_key, large_key) IN (0, 3)",
            "listing_photos_keys_check",
        ),
        Index(
            "listing_photos_unchecked_idx",
            "id",
            postgresql_where=text("checked_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"))
    position: Mapped[int]
    upload_key: Mapped[str] = mapped_column(unique=True)
    # The copies 400, 800 and 1,600 pixels wide, in the public bucket.
    small_key: Mapped[str | None]
    medium_key: Mapped[str | None]
    large_key: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    checked_at: Mapped[datetime | None]


class Auction(Base):
    """A published listing's auction. Its row is locked for every bid, open, close and cancel."""

    __tablename__ = "auctions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('scheduled', 'live', 'sold', 'unsold', 'cancelled')",
            "auctions_status_check",
        ),
        Index("auctions_status_ends_at_idx", "status", "ends_at"),
        Index("auctions_status_starts_at_idx", "status", "starts_at"),
        Index("auctions_status_price_idx", "status", "current_price_cents"),
        Index("auctions_status_bid_count_idx", "status", "bid_count"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"), unique=True)
    status: Mapped[str]
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime]
    current_price_cents: Mapped[int]
    leading_bid_id: Mapped[int | None] = mapped_column(
        ForeignKey("bids.id", name="auctions_leading_bid_id_fkey", use_alter=True)
    )
    bid_count: Mapped[int] = mapped_column(server_default="0")
    closed_at: Mapped[datetime | None]


class AuctionBidder(Base):
    """A person's number in one auction. The seller is 0. Deleting the account empties the link."""

    __tablename__ = "auction_bidders"
    __table_args__ = (UniqueConstraint("auction_id", "user_id"),)

    auction_id: Mapped[int] = mapped_column(ForeignKey("auctions.id"), primary_key=True)
    bidder_number: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)


class Bid(Base):
    """An accepted bid. `sequence` is its number in the auction, from 1."""

    __tablename__ = "bids"
    __table_args__ = (
        ForeignKeyConstraint(
            ["auction_id", "bidder_number"],
            ["auction_bidders.auction_id", "auction_bidders.bidder_number"],
        ),
        UniqueConstraint("auction_id", "sequence"),
        # A bidder number is one user in one auction, so a double submit is refused.
        UniqueConstraint("auction_id", "bidder_number", "client_token"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    auction_id: Mapped[int]
    bidder_number: Mapped[int]
    maximum_cents: Mapped[int]
    sequence: Mapped[int]
    client_token: Mapped[UUID]
    receipt_code: Mapped[str] = mapped_column(index=True)
    accepted_at: Mapped[datetime]


class BidSeal(Base):
    """The salt of a bid's seal, encrypted with SEAL_KEY. The close reveals it."""

    __tablename__ = "bid_seals"

    bid_id: Mapped[int] = mapped_column(ForeignKey("bids.id"), primary_key=True)
    encrypted_salt: Mapped[str]
    revealed_at: Mapped[datetime | None]


class LogEntry(Base):
    """One entry of an auction's public log. A trigger refuses UPDATE and DELETE."""

    __tablename__ = "log_entries"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('opened', 'bid', 'extended', 'revealed', 'closed', 'cancelled')",
            "log_entries_kind_check",
        ),
    )

    auction_id: Mapped[int] = mapped_column(ForeignKey("auctions.id"), primary_key=True)
    sequence: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    kind: Mapped[str]
    data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    previous_fingerprint: Mapped[str]
    fingerprint: Mapped[str]


class Watch(Base):
    __tablename__ = "watches"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    auction_id: Mapped[int] = mapped_column(
        ForeignKey("auctions.id"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Order(Base):
    """What the winner owes for a sold auction."""

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "status IN ('awaiting_payment', 'paid', 'unpaid')", "orders_status_check"
        ),
        CheckConstraint(
            "fee_cents + seller_amount_cents = final_price_cents", "orders_sum_check"
        ),
        Index("orders_status_pay_by_at_idx", "status", "pay_by_at"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    auction_id: Mapped[int] = mapped_column(ForeignKey("auctions.id"), unique=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    seller_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    final_price_cents: Mapped[int]
    fee_cents: Mapped[int]
    seller_amount_cents: Mapped[int]
    status: Mapped[str] = mapped_column(server_default="awaiting_payment")
    # The order's latest Checkout session, so at most one is open.
    stripe_session_id: Mapped[str | None] = mapped_column(unique=True)
    pay_by_at: Mapped[datetime]
    paid_at: Mapped[datetime | None]


class PaymentEvent(Base):
    """An event Stripe sent. A repeated one has the same ID and is stored once."""

    __tablename__ = "payment_events"

    stripe_event_id: Mapped[str] = mapped_column(primary_key=True)
    type: Mapped[str]
    stripe_session_id: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    processed_at: Mapped[datetime | None]


class StripeAccount(Base):
    """The Stripe account and mode the app first used, as `acct_…:test` or `acct_…:live`. They
    may not change (REQ-8 AC10). While the key points to another, payments are stopped, since
    `stopped_at`. One row at most."""

    __tablename__ = "stripe_accounts"
    __table_args__ = (CheckConstraint("id = 1", "stripe_accounts_one_row_check"),)

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    account: Mapped[str]
    stopped_at: Mapped[datetime | None]


class Rating(Base):
    """One side of a sale rating the other. A removed one is kept and never shown."""

    __tablename__ = "ratings"
    __table_args__ = (
        UniqueConstraint("order_id", "rater_id"),
        CheckConstraint("stars BETWEEN 1 AND 5", "ratings_stars_check"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    # Empty once the writer's account is deleted.
    rater_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    rated_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    stars: Mapped[int]
    comment: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    # The admin who removed it.
    removed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))


class AdminAction(Base):
    """One line of the admin log. It points to accounts and never holds a name or an email. A
    trigger refuses UPDATE and DELETE. An invite's own row points here."""

    __tablename__ = "admin_actions"
    __table_args__ = (
        CheckConstraint(
            "CASE action"
            " WHEN 'invite' THEN num_nonnulls(user_id, listing_id, rating_id, reason) = 0"
            " WHEN 'suspend' THEN num_nulls(user_id, reason) = 0"
            " WHEN 'restore' THEN num_nulls(user_id, reason) = 0"
            " WHEN 'remove_listing' THEN num_nulls(listing_id, reason) = 0"
            " WHEN 'remove_rating' THEN num_nulls(rating_id, reason) = 0"
            " ELSE false END",
            "admin_actions_action_check",
        ),
        CheckConstraint(
            "num_nonnulls(user_id, listing_id, rating_id) <= 1",
            "admin_actions_target_check",
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    admin_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str]
    # What was acted on: one of these, or none for an invite.
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    listing_id: Mapped[int | None] = mapped_column(ForeignKey("listings.id"))
    rating_id: Mapped[int | None] = mapped_column(ForeignKey("ratings.id"))
    reason: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Invite(Base):
    """An invitation to join. The email is erased when it is used or expires, and the hash is empty
    until the task that sends the email makes the token."""

    __tablename__ = "invites"
    __table_args__ = (
        Index(
            "invites_with_email_idx",
            "expires_at",
            postgresql_where=text("email IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    email: Mapped[str | None]
    token_hash: Mapped[str | None] = mapped_column(unique=True)
    admin_action_id: Mapped[int] = mapped_column(
        ForeignKey("admin_actions.id"), unique=True
    )
    new_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]


class Notification(Base):
    """An email to send once to a user, or to an invited person who has no account yet."""

    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("user_id", "kind", "subject_id"),
        UniqueConstraint("invite_id", "kind", "subject_id"),
        CheckConstraint(
            "num_nonnulls(user_id, invite_id) = 1", "notifications_recipient_check"
        ),
        Index(
            "notifications_waiting_idx",
            "id",
            postgresql_where=text("sent_at IS NULL AND skipped_at IS NULL"),
        ),
        # The bell's list: a user's rows, newest first (REQ-23 AC5).
        Index("notifications_user_notices_idx", "user_id", text("id DESC")),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    invite_id: Mapped[int | None] = mapped_column(ForeignKey("invites.id"))
    kind: Mapped[str]
    # The row the email is about. The kind says which table: a bid, an auction, a link's token.
    subject_id: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    claimed_at: Mapped[datetime | None]
    sent_at: Mapped[datetime | None]
    # The person has turned this kind off.
    skipped_at: Mapped[datetime | None]
    # A claim with no result has been reported, so it is reported once.
    stuck_reported_at: Mapped[datetime | None]


class PublishedFingerprint(Base):
    """The copy of a closed auction's log in the public repository."""

    __tablename__ = "published_fingerprints"

    auction_id: Mapped[int] = mapped_column(ForeignKey("auctions.id"), primary_key=True)
    fingerprint: Mapped[str]
    commit_sha: Mapped[str]
    published_at: Mapped[datetime] = mapped_column(server_default=func.now())


class RateLimit(Base):
    """The requests one key has made that still count: `count` of them, the oldest at
    `window_started_at`. `later_offsets` says how long after it each later one came. A row with
    fewer offsets than that counts the rest at `window_started_at`."""

    __tablename__ = "rate_limits"

    key: Mapped[str] = mapped_column(primary_key=True)
    window_started_at: Mapped[datetime]
    count: Mapped[int]
    later_offsets: Mapped[list[timedelta]] = mapped_column(
        ARRAY(Interval), server_default="{}"
    )


class LiveTicket(Base):
    """Proves once, within a minute, who opened a live connection."""

    __tablename__ = "live_tickets"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    # The session that asked for it. A ticket without one works for no one.
    session_hash: Mapped[str | None] = mapped_column(
        ForeignKey("sessions.token_hash", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]
