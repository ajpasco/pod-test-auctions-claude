"""Deleting an account (REQ-15 AC3). One shared row stands for every deleted account in its
orders, and a rating can lose its writer."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "stands_for_deleted",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )
    op.create_index(
        "users_stands_for_deleted_key",
        "users",
        ["stands_for_deleted"],
        unique=True,
        postgresql_where=sa.text("stands_for_deleted"),
    )
    op.alter_column("ratings", "rater_id", existing_type=sa.BigInteger(), nullable=True)


def downgrade() -> None:
    # A rating that lost its writer goes back to the shared row, which stays as a deleted account.
    op.execute(
        "UPDATE ratings SET rater_id = (SELECT id FROM users WHERE stands_for_deleted)"
        " WHERE rater_id IS NULL"
    )
    op.alter_column(
        "ratings", "rater_id", existing_type=sa.BigInteger(), nullable=False
    )
    op.drop_index("users_stands_for_deleted_key", table_name="users")
    op.drop_column("users", "stands_for_deleted")
