"""The seven categories (REQ-28 AC6). Each listing's old category is copied into
listing_category_before, then the ten old names map to the seven new ones as the PRD's
"Categories" assumption says. The search column is generated, so it follows."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "listing_category_before",
        sa.Column("listing_id", sa.BigInteger(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
            name=op.f("listing_category_before_listing_id_fkey"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "listing_id", name=op.f("listing_category_before_pkey")
        ),
    )
    op.execute(
        "INSERT INTO listing_category_before (listing_id, category)"
        " SELECT id, category FROM listings WHERE category IS NOT NULL"
    )
    # Watches, Cameras, Cars and Other stay as they are.
    op.execute(
        "UPDATE listings SET category = CASE category"
        " WHEN 'Furniture' THEN 'Design' WHEN 'Lighting' THEN 'Design'"
        " WHEN 'Art' THEN 'Design' WHEN 'Audio' THEN 'Music'"
        " WHEN 'Instruments' THEN 'Music' WHEN 'Bicycles' THEN 'Other' END"
        " WHERE category IN"
        " ('Furniture', 'Lighting', 'Art', 'Audio', 'Instruments', 'Bicycles')"
    )


def downgrade() -> None:
    # The copied name comes back wherever the category is still the one the upgrade gave.
    op.execute(
        "UPDATE listings SET category = before.category"
        " FROM listing_category_before before"
        " WHERE before.listing_id = listings.id AND listings.category = CASE before.category"
        " WHEN 'Furniture' THEN 'Design' WHEN 'Lighting' THEN 'Design'"
        " WHEN 'Art' THEN 'Design' WHEN 'Audio' THEN 'Music'"
        " WHEN 'Instruments' THEN 'Music' WHEN 'Bicycles' THEN 'Other'"
        " ELSE before.category END"
    )
    # Any other new name is a seller's choice since the upgrade, kept as its nearest old name.
    # Fashion had none. No old name is one of these, so a listing put back above stays as it is.
    op.execute(
        "UPDATE listings SET category = CASE category"
        " WHEN 'Design' THEN 'Furniture' WHEN 'Music' THEN 'Audio' ELSE 'Other' END"
        " WHERE category IN ('Design', 'Music', 'Fashion')"
    )
    op.drop_table("listing_category_before")
