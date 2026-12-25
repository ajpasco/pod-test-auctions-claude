"""When the team was told a backup or restore test is overdue (REQ-16 AC7). The sweep marks the
newest run it alerted about, so each overdue spell is one alert, however many sweeps see it."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "ops_runs", sa.Column("overdue_reported_at", sa.DateTime(timezone=True))
    )


def downgrade() -> None:
    op.drop_column("ops_runs", "overdue_reported_at")
