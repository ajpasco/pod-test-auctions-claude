"""Rate limits count requests in any window, not in windows that begin with a first request: each
key keeps how long after its oldest counted request each later one came (BUG-28)."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "rate_limits",
        sa.Column(
            "later_offsets",
            postgresql.ARRAY(sa.Interval()),
            nullable=False,
            server_default="{}",
        ),
    )


def downgrade() -> None:
    op.drop_column("rate_limits", "later_offsets")
