"""The app's migrations make every table, remove them all, and make them again."""

import os
from collections.abc import Iterator

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from tests.support.servers import run

# The tables of the data model in docs/spec.md.
TABLES = set(
    """users sessions account_tokens invites listings listing_photos auctions auction_bidders bids
    bid_seals log_entries watches notifications orders payment_events ratings admin_actions
    published_fingerprints rate_limits live_tickets worker_heartbeats ops_runs
    listing_category_before stripe_accounts""".split()
)


@pytest.fixture
def fresh_database() -> Iterator[str]:
    """The address of a new, empty database, which is dropped afterwards."""
    address = os.environ["DATABASE_URL"]
    name = f"{conninfo_to_dict(address)['dbname']}_round_trip"
    drop = sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(
        sql.Identifier(name)
    )
    with psycopg.connect(
        make_conninfo(address, dbname="postgres"), autocommit=True
    ) as server:
        server.execute(drop)
        server.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            yield f"{address.rpartition('/')[0]}/{name}"
        finally:
            server.execute(drop)


def alembic(address: str, *command: str) -> None:
    done = run(
        *("uv", "run", "--directory", "api", "alembic", *command),
        env={**os.environ, "DATABASE_URL": address},
    )
    assert done.returncode == 0, done.stdout + done.stderr


def left_in(address: str) -> tuple[set[str], set[str]]:
    """The tables, and the functions and sequences not owned by a table."""
    with psycopg.connect(address) as connection:
        tables = connection.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
        ).fetchall()
        others = connection.execute(
            "SELECT proname FROM pg_proc WHERE pronamespace = 'public'::regnamespace"
            " UNION SELECT sequencename FROM pg_sequences WHERE schemaname = 'public'"
        ).fetchall()
    return {name for (name,) in tables} - {"alembic_version"}, {
        name for (name,) in others
    }


def test_up_down_and_up_again(fresh_database: str) -> None:
    alembic(fresh_database, "upgrade", "app@head")
    made = left_in(fresh_database)
    assert made[0] == TABLES
    alembic(fresh_database, "downgrade", "base")
    assert left_in(fresh_database) == (set(), set())
    alembic(fresh_database, "upgrade", "app@head")
    assert left_in(fresh_database) == made
