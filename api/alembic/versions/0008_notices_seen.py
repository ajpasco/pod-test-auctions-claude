"""The bell: the newest notice each user's panel has shown, and the index of a user's notices,
newest first (REQ-23 AC5, AC6)."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("notices_seen_id", sa.BigInteger()))
    op.create_index(
        "notifications_user_notices_idx",
        "notifications",
        ["user_id", sa.text("id DESC")],
    )


def downgrade() -> None:
    op.drop_index("notifications_user_notices_idx", table_name="notifications")
    op.drop_column("users", "notices_seen_id")
