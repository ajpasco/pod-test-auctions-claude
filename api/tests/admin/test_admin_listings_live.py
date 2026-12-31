"""Each row of Admin · Listings carries the lot's end, which the page's live updates need, so its
price, bid count and status move as My listings' do (REQ-5 AC1, REQ-11 AC1; BUG-223;
docs/mockup.html#a-listings)."""

from datetime import datetime

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.main import app
from tests.admin.test_remove_listing import admin, find, remove
from tests.listings.test_editing import auction_of, listed

pytestmark = pytest.mark.anyio

# The fixture, shared with the removal's tests.
__all__ = ["admin"]


async def test_each_found_row_has_its_auctions_end(
    client: AsyncClient, db: AsyncSession, admin: dict[str, str]
) -> None:
    editor = await listed(client, db)
    auction = await auction_of(db, editor)
    (row,) = (await find(client, admin, str(editor.lot_number)))["listings"]
    assert datetime.fromisoformat(row["ends_at"]) == auction.ends_at


async def test_the_row_after_a_removal_has_its_auctions_end(
    client: AsyncClient,
    db: AsyncSession,
    sessions: async_sessionmaker[AsyncSession],
    admin: dict[str, str],
) -> None:
    editor = await listed(client, db)
    auction = await auction_of(db, editor)
    answer = await remove(client, admin, sessions, editor.listing_id)
    assert answer["status"] == "cancelled"
    assert datetime.fromisoformat(answer["ends_at"]) == auction.ends_at


def test_the_answer_names_ends_at_as_a_required_field() -> None:
    row = app.openapi()["components"]["schemas"]["AdminListingOut"]
    assert "ends_at" in row["required"]
    assert row["properties"]["ends_at"]["format"] == "date-time"
