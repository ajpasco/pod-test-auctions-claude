"""Each live ticket names the session that asked for it, so that ending the session ends the
live status it gave (REQ-5, REQ-1 AC7)."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("live_tickets", sa.Column("session_hash", sa.Text(), nullable=True))
    op.create_index(
        op.f("ix_live_tickets_session_hash"),
        "live_tickets",
        ["session_hash"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("live_tickets_session_hash_fkey"),
        "live_tickets",
        "sessions",
        ["session_hash"],
        ["token_hash"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("live_tickets_session_hash_fkey"), "live_tickets", type_="foreignkey"
    )
    op.drop_index(op.f("ix_live_tickets_session_hash"), table_name="live_tickets")
    op.drop_column("live_tickets", "session_hash")
