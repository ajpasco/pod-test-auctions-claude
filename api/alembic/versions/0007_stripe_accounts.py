"""The Stripe account and mode the app first used, and since when payments are stopped because the
key points to another (REQ-8 AC10, AC11, BUG-256). One row at most."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stripe_accounts",
        sa.Column("id", sa.SmallInteger(), primary_key=True, autoincrement=False),
        sa.Column("account", sa.Text(), nullable=False),
        sa.Column("stopped_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("id = 1", name="stripe_accounts_one_row_check"),
    )


def downgrade() -> None:
    op.drop_table("stripe_accounts")
