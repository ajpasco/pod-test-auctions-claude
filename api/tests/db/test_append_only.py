"""The database itself refuses to change a log entry or an admin action (rule 16)."""

import os
from collections.abc import Iterator

import psycopg
import pytest

ROWS = """
INSERT INTO users (id, display_name) VALUES (1, 'Dana Whitfield');
INSERT INTO listings (id, seller_id) VALUES (1, 1);
INSERT INTO auctions (id, listing_id, status, starts_at, ends_at, current_price_cents)
    VALUES (1, 1, 'live', now(), now(), 100);
INSERT INTO log_entries
    (auction_id, sequence, kind, data, previous_fingerprint, fingerprint)
    VALUES (1, 1, 'opened', '{}', 'a', 'b');
INSERT INTO admin_actions (admin_id, action) VALUES (1, 'invite');
"""


@pytest.fixture
def database() -> Iterator[psycopg.Connection]:
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as connection:
        connection.execute(ROWS)
        yield connection


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE log_entries SET data = '{\"changed\": 1}'",
        "DELETE FROM log_entries",
        "UPDATE admin_actions SET reason = 'changed'",
        "DELETE FROM admin_actions",
        "UPDATE log_entries SET sequence = 2 WHERE auction_id = 1",
    ],
)
def test_a_change_is_refused(statement: str, database: psycopg.Connection) -> None:
    table = "log_entries" if "log_entries" in statement else "admin_actions"
    before = database.execute(f"SELECT * FROM {table}".encode()).fetchall()
    assert len(before) == 1
    with pytest.raises(psycopg.errors.RaiseException, match=f"{table} .*append-only"):
        database.execute(statement.encode())
    assert database.execute(f"SELECT * FROM {table}".encode()).fetchall() == before
