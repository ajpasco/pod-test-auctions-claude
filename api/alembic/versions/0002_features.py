"""The tables of every feature, and the trigger that keeps the bid log and the admin log as
they were written."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


# Nobody can change a line of these, whatever the code above the database does.
APPEND_ONLY = ("log_entries", "admin_actions")


def upgrade() -> None:
    op.execute("CREATE SEQUENCE lot_numbers START WITH 2001")
    op.create_table(
        "payment_events",
        sa.Column("stripe_event_id", sa.Text(), nullable=False),
        sa.Column("type", sa.Text(), nullable=False),
        sa.Column("stripe_session_id", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("stripe_event_id"),
    )
    op.create_table(
        "rate_limits",
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("count", sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )
    op.create_table(
        "account_tokens",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "kind IN ('confirm_email', 'reset_password')",
            name="account_tokens_kind_check",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index(
        op.f("ix_account_tokens_user_id"), "account_tokens", ["user_id"], unique=False
    )
    op.create_table(
        "listings",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("seller_id", sa.BigInteger(), nullable=False),
        sa.Column("lot_number", sa.BigInteger(), nullable=True),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.Text(), nullable=True),
        sa.Column("location", sa.Text(), nullable=True),
        sa.Column("starting_price_cents", sa.BigInteger(), nullable=True),
        sa.Column("length_days", sa.BigInteger(), nullable=True),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.Text(), server_default="draft", nullable=False),
        sa.Column(
            "search_vector",
            postgresql.TSVECTOR(),
            sa.Computed(
                "to_tsvector('english'::regconfig, coalesce(title, '') || ' ' || coalesce(description, '') || ' ' || coalesce(category, '') || ' ' || coalesce(location, ''))",
                persisted=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status = 'draft' OR num_nulls(lot_number, title, description, category, location, starting_price_cents, length_days, published_at) = 0",
            name="listings_published_check",
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'published')", name="listings_status_check"
        ),
        sa.ForeignKeyConstraint(
            ["seller_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("lot_number"),
    )
    op.create_index(
        op.f("ix_listings_category"), "listings", ["category"], unique=False
    )
    op.create_index(
        op.f("ix_listings_seller_id"), "listings", ["seller_id"], unique=False
    )
    op.create_index(
        "listings_search_vector_idx",
        "listings",
        ["search_vector"],
        unique=False,
        postgresql_using="gin",
    )
    op.create_table(
        "live_tickets",
        sa.Column("token_hash", sa.Text(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("token_hash"),
    )
    op.create_index(
        op.f("ix_live_tickets_user_id"), "live_tickets", ["user_id"], unique=False
    )
    op.create_table(
        "auctions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("listing_id", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("current_price_cents", sa.BigInteger(), nullable=False),
        sa.Column("leading_bid_id", sa.BigInteger(), nullable=True),
        sa.Column("bid_count", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('scheduled', 'live', 'sold', 'unsold', 'cancelled')",
            name="auctions_status_check",
        ),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("listing_id"),
    )
    op.create_index(
        "auctions_status_bid_count_idx",
        "auctions",
        ["status", "bid_count"],
        unique=False,
    )
    op.create_index(
        "auctions_status_ends_at_idx", "auctions", ["status", "ends_at"], unique=False
    )
    op.create_index(
        "auctions_status_price_idx",
        "auctions",
        ["status", "current_price_cents"],
        unique=False,
    )
    op.create_index(
        "auctions_status_starts_at_idx",
        "auctions",
        ["status", "starts_at"],
        unique=False,
    )
    op.create_table(
        "listing_photos",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("listing_id", sa.BigInteger(), nullable=False),
        sa.Column("position", sa.BigInteger(), nullable=False),
        sa.Column("upload_key", sa.Text(), nullable=False),
        sa.Column("small_key", sa.Text(), nullable=True),
        sa.Column("medium_key", sa.Text(), nullable=True),
        sa.Column("large_key", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "num_nulls(small_key, medium_key, large_key) IN (0, 3)",
            name="listing_photos_keys_check",
        ),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("listing_id", "position"),
        sa.UniqueConstraint("upload_key"),
    )
    op.create_index(
        "listing_photos_unchecked_idx",
        "listing_photos",
        ["id"],
        unique=False,
        postgresql_where=sa.text("checked_at IS NULL"),
    )
    op.create_table(
        "auction_bidders",
        sa.Column("auction_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "bidder_number", sa.BigInteger(), autoincrement=False, nullable=False
        ),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("auction_id", "bidder_number"),
        sa.UniqueConstraint("auction_id", "user_id"),
    )
    op.create_index(
        op.f("ix_auction_bidders_user_id"), "auction_bidders", ["user_id"], unique=False
    )
    op.create_table(
        "log_entries",
        sa.Column("auction_id", sa.BigInteger(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("previous_fingerprint", sa.Text(), nullable=False),
        sa.Column("fingerprint", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "kind IN ('opened', 'bid', 'extended', 'revealed', 'closed', 'cancelled')",
            name="log_entries_kind_check",
        ),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
        ),
        sa.PrimaryKeyConstraint("auction_id", "sequence"),
    )
    op.create_table(
        "orders",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("auction_id", sa.BigInteger(), nullable=False),
        sa.Column("buyer_id", sa.BigInteger(), nullable=False),
        sa.Column("seller_id", sa.BigInteger(), nullable=False),
        sa.Column("final_price_cents", sa.BigInteger(), nullable=False),
        sa.Column("fee_cents", sa.BigInteger(), nullable=False),
        sa.Column("seller_amount_cents", sa.BigInteger(), nullable=False),
        sa.Column(
            "status", sa.Text(), server_default="awaiting_payment", nullable=False
        ),
        sa.Column("stripe_session_id", sa.Text(), nullable=True),
        sa.Column("pay_by_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('awaiting_payment', 'paid', 'unpaid')",
            name="orders_status_check",
        ),
        sa.CheckConstraint(
            "fee_cents + seller_amount_cents = final_price_cents",
            name="orders_sum_check",
        ),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["buyer_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["seller_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("auction_id"),
        sa.UniqueConstraint("stripe_session_id"),
    )
    op.create_index(op.f("ix_orders_buyer_id"), "orders", ["buyer_id"], unique=False)
    op.create_index(op.f("ix_orders_seller_id"), "orders", ["seller_id"], unique=False)
    op.create_index(
        "orders_status_pay_by_at_idx", "orders", ["status", "pay_by_at"], unique=False
    )
    op.create_table(
        "published_fingerprints",
        sa.Column("auction_id", sa.BigInteger(), nullable=False),
        sa.Column("fingerprint", sa.Text(), nullable=False),
        sa.Column("commit_sha", sa.Text(), nullable=False),
        sa.Column(
            "published_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
        ),
        sa.PrimaryKeyConstraint("auction_id"),
    )
    op.create_table(
        "watches",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("auction_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("user_id", "auction_id"),
    )
    op.create_index(
        op.f("ix_watches_auction_id"), "watches", ["auction_id"], unique=False
    )
    op.create_table(
        "bids",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("auction_id", sa.BigInteger(), nullable=False),
        sa.Column("bidder_number", sa.BigInteger(), nullable=False),
        sa.Column("maximum_cents", sa.BigInteger(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), nullable=False),
        sa.Column("client_token", sa.Uuid(), nullable=False),
        sa.Column("receipt_code", sa.Text(), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["auction_id", "bidder_number"],
            ["auction_bidders.auction_id", "auction_bidders.bidder_number"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("auction_id", "bidder_number", "client_token"),
        sa.UniqueConstraint("auction_id", "sequence"),
    )
    op.create_index(
        op.f("ix_bids_receipt_code"), "bids", ["receipt_code"], unique=False
    )
    op.create_table(
        "ratings",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("order_id", sa.BigInteger(), nullable=False),
        sa.Column("rater_id", sa.BigInteger(), nullable=False),
        sa.Column("rated_id", sa.BigInteger(), nullable=False),
        sa.Column("stars", sa.BigInteger(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_by_id", sa.BigInteger(), nullable=True),
        sa.CheckConstraint("stars BETWEEN 1 AND 5", name="ratings_stars_check"),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
        ),
        sa.ForeignKeyConstraint(
            ["rated_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["rater_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["removed_by_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_id", "rater_id"),
    )
    op.create_index(op.f("ix_ratings_rated_id"), "ratings", ["rated_id"], unique=False)
    op.create_table(
        "admin_actions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("admin_id", sa.BigInteger(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("listing_id", sa.BigInteger(), nullable=True),
        sa.Column("rating_id", sa.BigInteger(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "CASE action WHEN 'invite' THEN num_nonnulls(user_id, listing_id, rating_id, reason) = 0 WHEN 'suspend' THEN num_nulls(user_id, reason) = 0 WHEN 'restore' THEN num_nulls(user_id, reason) = 0 WHEN 'remove_listing' THEN num_nulls(listing_id, reason) = 0 WHEN 'remove_rating' THEN num_nulls(rating_id, reason) = 0 ELSE false END",
            name="admin_actions_action_check",
        ),
        sa.CheckConstraint(
            "num_nonnulls(user_id, listing_id, rating_id) <= 1",
            name="admin_actions_target_check",
        ),
        sa.ForeignKeyConstraint(
            ["admin_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
        ),
        sa.ForeignKeyConstraint(
            ["rating_id"],
            ["ratings.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "bid_seals",
        sa.Column("bid_id", sa.BigInteger(), nullable=False),
        sa.Column("encrypted_salt", sa.Text(), nullable=False),
        sa.Column("revealed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["bid_id"],
            ["bids.id"],
        ),
        sa.PrimaryKeyConstraint("bid_id"),
    )
    op.create_table(
        "invites",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("email", sa.Text(), nullable=True),
        sa.Column("token_hash", sa.Text(), nullable=True),
        sa.Column("admin_action_id", sa.BigInteger(), nullable=False),
        sa.Column("new_user_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["admin_action_id"],
            ["admin_actions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["new_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("admin_action_id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index(
        "invites_with_email_idx",
        "invites",
        ["expires_at"],
        unique=False,
        postgresql_where=sa.text("email IS NOT NULL"),
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("invite_id", sa.BigInteger(), nullable=True),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("subject_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("skipped_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stuck_reported_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "num_nonnulls(user_id, invite_id) = 1", name="notifications_recipient_check"
        ),
        sa.ForeignKeyConstraint(
            ["invite_id"],
            ["invites.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("invite_id", "kind", "subject_id"),
        sa.UniqueConstraint("user_id", "kind", "subject_id"),
    )
    op.create_index(
        "notifications_waiting_idx",
        "notifications",
        ["id"],
        unique=False,
        postgresql_where=sa.text("sent_at IS NULL AND skipped_at IS NULL"),
    )
    op.create_foreign_key(
        "auctions_leading_bid_id_fkey", "auctions", "bids", ["leading_bid_id"], ["id"]
    )
    op.execute(
        """
        CREATE FUNCTION refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
        END
        $$
        """
    )
    for table in APPEND_ONLY:
        op.execute(
            f"CREATE TRIGGER {table}_append_only BEFORE UPDATE OR DELETE ON {table}"
            " FOR EACH STATEMENT EXECUTE FUNCTION refuse_change()"
        )


def downgrade() -> None:
    op.drop_constraint("auctions_leading_bid_id_fkey", "auctions")
    op.drop_table("notifications")
    op.drop_table("invites")
    op.drop_table("bid_seals")
    op.drop_table("admin_actions")
    op.drop_table("ratings")
    op.drop_table("bids")
    op.drop_table("watches")
    op.drop_table("published_fingerprints")
    op.drop_table("orders")
    op.drop_table("log_entries")
    op.drop_table("auction_bidders")
    op.drop_table("listing_photos")
    op.drop_table("auctions")
    op.drop_table("live_tickets")
    op.drop_table("listings")
    op.drop_table("account_tokens")
    op.drop_table("rate_limits")
    op.drop_table("payment_events")
    op.execute("DROP FUNCTION refuse_change()")
    op.execute("DROP SEQUENCE lot_numbers")
