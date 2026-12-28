"""The broken release's migration: it adds a column, which the release before it must run with
(proof/operations/rollback.py)."""

import sqlalchemy as sa
from alembic import op

revision = "proof_release_column"
down_revision = "@APP_HEAD@"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("listings", sa.Column("proof_release_note", sa.Text()))


def downgrade() -> None:
    op.drop_column("listings", "proof_release_note")
