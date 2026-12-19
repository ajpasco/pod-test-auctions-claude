"""Every unique rule in the data model is kept by the database itself."""

from typing import Any
from uuid import UUID

import psycopg
import pytest
from sqlalchemy import func, insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Base

pytestmark = pytest.mark.anyio

NOW = func.now()
Row = dict[str, Any]

# Two rows for each table that differ in every unique rule, and the columns of each rule. Rows come
# after the ones they point to.
TABLES: list[tuple[str, Row, Row, list[tuple[str, ...]]]] = [
    (
        "users",
        {"id": 1, "email": "priya@example.com", "display_name": "Priya Raman"},
        {"id": 2, "email": "theo@example.com", "display_name": "Theo Lind"},
        [("email",), ("display_name",)],
    ),
    (
        "sessions",
        {"token_hash": "a", "user_id": 1, "expires_at": NOW},
        {"token_hash": "b", "user_id": 1, "expires_at": NOW},
        [("token_hash",)],
    ),
    (
        "account_tokens",
        {"kind": "confirm_email", "token_hash": "a", "user_id": 1, "expires_at": NOW},
        {"kind": "confirm_email", "token_hash": "b", "user_id": 1, "expires_at": NOW},
        [("token_hash",)],
    ),
    (
        "listings",
        {"id": 1, "seller_id": 1, "lot_number": 1308},
        {"id": 2, "seller_id": 1, "lot_number": 1309},
        [("lot_number",)],
    ),
    (
        "listing_photos",
        {"listing_id": 1, "position": 1, "upload_key": "a"},
        {"listing_id": 1, "position": 2, "upload_key": "b"},
        [("listing_id", "position"), ("upload_key",)],
    ),
    (
        "auctions",
        {
            "id": 1,
            "listing_id": 1,
            "status": "live",
            "starts_at": NOW,
            "ends_at": NOW,
            "current_price_cents": 100,
        },
        {
            "id": 2,
            "listing_id": 2,
            "status": "live",
            "starts_at": NOW,
            "ends_at": NOW,
            "current_price_cents": 100,
        },
        [("listing_id",)],
    ),
    (
        "auction_bidders",
        {"auction_id": 1, "user_id": 1, "bidder_number": 0},
        {"auction_id": 1, "user_id": 2, "bidder_number": 1},
        [("auction_id", "user_id"), ("auction_id", "bidder_number")],
    ),
    (
        "bids",
        {
            "id": 1,
            "auction_id": 1,
            "bidder_number": 1,
            "maximum_cents": 100,
            "sequence": 1,
            "client_token": UUID(int=1),
            "receipt_code": "1-a",
            "accepted_at": NOW,
        },
        {
            "id": 2,
            "auction_id": 1,
            "bidder_number": 1,
            "maximum_cents": 200,
            "sequence": 2,
            "client_token": UUID(int=2),
            "receipt_code": "2-b",
            "accepted_at": NOW,
        },
        [
            ("auction_id", "sequence"),
            ("auction_id", "bidder_number", "client_token"),
        ],
    ),
    (
        "bid_seals",
        {"bid_id": 1, "encrypted_salt": "a"},
        {"bid_id": 2, "encrypted_salt": "b"},
        [("bid_id",)],
    ),
    (
        "log_entries",
        {
            "auction_id": 1,
            "sequence": 1,
            "kind": "opened",
            "data": {},
            "previous_fingerprint": "0",
            "fingerprint": "a",
        },
        {
            "auction_id": 1,
            "sequence": 2,
            "kind": "bid",
            "data": {},
            "previous_fingerprint": "a",
            "fingerprint": "b",
        },
        [("auction_id", "sequence")],
    ),
    (
        "watches",
        {"user_id": 1, "auction_id": 1},
        {"user_id": 1, "auction_id": 2},
        [("user_id", "auction_id")],
    ),
    (
        "admin_actions",
        {"id": 1, "admin_id": 1, "action": "invite"},
        {"id": 2, "admin_id": 1, "action": "invite"},
        [("id",)],
    ),
    (
        "invites",
        {
            "id": 1,
            "email": "marcus@example.com",
            "token_hash": "a",
            "admin_action_id": 1,
            "expires_at": NOW,
        },
        {
            "id": 2,
            "email": "marcus@example.com",
            "token_hash": "b",
            "admin_action_id": 2,
            "expires_at": NOW,
        },
        [("token_hash",), ("admin_action_id",)],
    ),
    (
        "notifications",
        {"user_id": 1, "kind": "outbid", "subject_id": 1},
        {"user_id": 1, "kind": "outbid", "subject_id": 2},
        [("user_id", "kind", "subject_id")],
    ),
    (
        "notifications",
        {"invite_id": 1, "kind": "invite", "subject_id": 1},
        {"invite_id": 2, "kind": "invite", "subject_id": 1},
        [("invite_id", "kind", "subject_id")],
    ),
    (
        "orders",
        {
            "id": 1,
            "auction_id": 1,
            "buyer_id": 2,
            "seller_id": 1,
            "final_price_cents": 78000,
            "fee_cents": 3900,
            "seller_amount_cents": 74100,
            "stripe_session_id": "a",
            "pay_by_at": NOW,
        },
        {
            "id": 2,
            "auction_id": 2,
            "buyer_id": 2,
            "seller_id": 1,
            "final_price_cents": 78000,
            "fee_cents": 3900,
            "seller_amount_cents": 74100,
            "stripe_session_id": "b",
            "pay_by_at": NOW,
        },
        [("auction_id",), ("stripe_session_id",)],
    ),
    (
        "payment_events",
        {"stripe_event_id": "a", "type": "x", "stripe_session_id": "a"},
        {"stripe_event_id": "b", "type": "x", "stripe_session_id": "a"},
        [("stripe_event_id",)],
    ),
    (
        "ratings",
        {"order_id": 1, "rater_id": 1, "rated_id": 2, "stars": 5},
        {"order_id": 1, "rater_id": 2, "rated_id": 1, "stars": 5},
        [("order_id", "rater_id")],
    ),
    (
        "published_fingerprints",
        {"auction_id": 1, "fingerprint": "a", "commit_sha": "a"},
        {"auction_id": 2, "fingerprint": "b", "commit_sha": "b"},
        [("auction_id",)],
    ),
    (
        "rate_limits",
        {"key": "a", "window_started_at": NOW, "count": 1},
        {"key": "b", "window_started_at": NOW, "count": 1},
        [("key",)],
    ),
    (
        "live_tickets",
        {"token_hash": "a", "user_id": 1, "expires_at": NOW},
        {"token_hash": "b", "user_id": 1, "expires_at": NOW},
        [("token_hash",)],
    ),
    (
        "worker_heartbeats",
        {"worker": "a", "last_seen_at": NOW},
        {"worker": "b", "last_seen_at": NOW},
        [("worker",)],
    ),
]
CASES = [
    pytest.param(index, rule, id=f"{table}-{'-'.join(rule)}")
    for index, (table, _, _, rules) in enumerate(TABLES)
    for rule in rules
]


async def add(db: AsyncSession, table: str, row: Row) -> None:
    await db.execute(insert(Base.metadata.tables[table]).values(**row))


async def test_rows_that_break_no_rule_are_accepted(db: AsyncSession) -> None:
    for table, first, second, _ in TABLES:
        await add(db, table, first)
        await add(db, table, second)
    await db.commit()


@pytest.mark.parametrize(("index", "rule"), CASES)
async def test_a_second_row_is_refused(
    index: int, rule: tuple[str, ...], db: AsyncSession
) -> None:
    for table, first, second, _ in TABLES[:index]:
        await add(db, table, first)
        await add(db, table, second)
    table, first, second, _ = TABLES[index]
    await add(db, table, first)
    with pytest.raises(IntegrityError) as refused:
        await add(db, table, {**second, **{column: first[column] for column in rule}})
    assert isinstance(refused.value.orig, psycopg.errors.UniqueViolation)


@pytest.mark.parametrize("column", ["email", "display_name"])
async def test_letter_case_does_not_make_a_name_or_email_new(
    column: str, db: AsyncSession
) -> None:
    _, first, second, _ = TABLES[0]
    await add(db, "users", first)
    with pytest.raises(IntegrityError) as refused:
        await add(db, "users", {**second, column: first[column].upper()})
    assert isinstance(refused.value.orig, psycopg.errors.UniqueViolation)


async def test_two_deleted_accounts_can_have_bid_in_one_auction(
    db: AsyncSession,
) -> None:
    for table, first, second, _ in TABLES[:6]:
        await add(db, table, first)
        await add(db, table, second)
    for number in (1, 2):
        row = {"auction_id": 1, "user_id": None, "bidder_number": number}
        await add(db, "auction_bidders", row)
    await db.commit()
