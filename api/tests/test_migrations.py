"""The models and the migrations describe the same tables. `checks/test` runs the round trip."""

import os
from collections.abc import Iterator

import psycopg
import pytest

from tests.support.servers import run


def test_models_match_the_migrations() -> None:
    done = run(
        "uv", "run", "--directory", "api", "alembic", "check", env=dict(os.environ)
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_every_branch_is_at_its_newest_revision() -> None:
    done = run(
        *("uv", "run", "--directory", "api", "alembic", "current", "--check-heads"),
        env=dict(os.environ),
    )
    assert done.returncode == 0, done.stdout + done.stderr


# The category revision (REQ-28 AC6): each of the ten old names and the new one it maps to.
OLD_TO_NEW = {
    "Furniture": "Design",
    "Lighting": "Design",
    "Art": "Design",
    "Audio": "Music",
    "Instruments": "Music",
    "Bicycles": "Other",
    "Other": "Other",
    "Watches": "Watches",
    "Cameras": "Cameras",
    "Cars": "Cars",
}
BEFORE_CATEGORIES = "0003"


def alembic(*arguments: str) -> None:
    done = run(
        "uv", "run", "--directory", "api", "alembic", *arguments, env=dict(os.environ)
    )
    assert done.returncode == 0, done.stdout + done.stderr


def sql(statement: str, *values: object) -> list[tuple[object, ...]]:
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
        cursor = connection.execute(statement.encode(), values)
        return cursor.fetchall() if cursor.description else []


def categories() -> dict[str, str]:
    return dict(sql("SELECT title, category FROM listings"))  # type: ignore[arg-type]


@pytest.fixture
def before_categories() -> Iterator[int]:
    """A database one revision before the categories, holding a seller. It ends at the newest."""
    alembic("downgrade", BEFORE_CATEGORIES)
    try:
        [(seller,)] = sql(
            "INSERT INTO users (email, display_name) VALUES ('theo@example.com', 'Theo')"
            " RETURNING id"
        )
        yield int(seller)  # type: ignore[call-overload]
    finally:
        alembic("upgrade", "heads")


def add_listing(seller: int, title: str, category: str) -> None:
    sql(
        "INSERT INTO listings (seller_id, title, category) VALUES (%s, %s, %s)",
        seller,
        title,
        category,
    )


def test_upgrading_maps_all_ten_old_names_and_keeps_a_copy(
    before_categories: int,
) -> None:
    for old in OLD_TO_NEW:
        add_listing(before_categories, f"A {old} lot", old)
    sql(
        "INSERT INTO listings (seller_id, title) VALUES (%s, 'A draft')",
        before_categories,
    )
    alembic("upgrade", "app@head")
    assert categories() == {
        **{f"A {old} lot": new for old, new in OLD_TO_NEW.items()},
        "A draft": None,
    }
    kept = sql(
        "SELECT title, before.category FROM listing_category_before before"
        " JOIN listings ON listings.id = before.listing_id"
    )
    assert dict(kept) == {f"A {old} lot": old for old in OLD_TO_NEW}  # type: ignore[arg-type]
    # The search follows the new name.
    [(found,)] = sql(
        "SELECT count(*) FROM listings WHERE search_vector @@ plainto_tsquery('english', 'music')"
    )
    assert found == 2


def test_downgrading_puts_each_old_name_back(before_categories: int) -> None:
    for old in OLD_TO_NEW:
        add_listing(before_categories, f"A {old} lot", old)
    alembic("upgrade", "app@head")
    alembic("downgrade", BEFORE_CATEGORIES)
    assert categories() == {f"A {old} lot": old for old in OLD_TO_NEW}
    [(left,)] = sql(
        "SELECT count(*) FROM information_schema.tables"
        " WHERE table_name = 'listing_category_before'"
    )
    assert left == 0


def test_a_later_choice_is_mapped_back_by_the_reverse_table(
    before_categories: int,
) -> None:
    add_listing(before_categories, "Chair", "Furniture")
    add_listing(before_categories, "Lamp", "Lighting")
    add_listing(before_categories, "Bike", "Bicycles")
    alembic("upgrade", "app@head")
    add_listing(before_categories, "New design", "Design")
    add_listing(before_categories, "New fashion", "Fashion")
    add_listing(before_categories, "New music", "Music")
    add_listing(before_categories, "New other", "Other")
    # The seller moves the lamp to Music after the upgrade, and that choice stays.
    sql("UPDATE listings SET category = 'Music' WHERE title = 'Lamp'")
    alembic("downgrade", BEFORE_CATEGORIES)
    assert categories() == {
        "Chair": "Furniture",
        "Lamp": "Audio",
        "Bike": "Bicycles",
        "New design": "Furniture",
        "New fashion": "Other",
        "New music": "Audio",
        "New other": "Other",
    }


# The bell's revision (REQ-23 AC6, STR-70): the seen mark and the index of each user's notices.
BEFORE_NOTICES = "0007"


def test_the_bell_revision_downgrade_drops_its_column_and_index() -> None:
    def present() -> tuple[object, object]:
        [(column,)] = sql(
            "SELECT count(*) FROM information_schema.columns"
            " WHERE table_name = 'users' AND column_name = 'notices_seen_id'"
        )
        [(index,)] = sql(
            "SELECT count(*) FROM pg_indexes WHERE indexname = 'notifications_user_notices_idx'"
        )
        return column, index

    assert present() == (1, 1)
    alembic("downgrade", BEFORE_NOTICES)
    try:
        assert present() == (0, 0)
    finally:
        alembic("upgrade", "heads")
    assert present() == (1, 1)
