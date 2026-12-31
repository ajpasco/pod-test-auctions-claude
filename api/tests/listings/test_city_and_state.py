"""A location is a city and state of up to 60 characters, in a draft, at publishing and in an edit
before the first bid. Listings already saved keep theirs (REQ-2 AC1 and its table, D-20; BUG-390;
docs/mockup.html#s-errors)."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Listing
from tests.listings.test_drafts import MESSAGES, Seller, refused, seller
from tests.listings.test_editing import listed

pytestmark = pytest.mark.anyio

# The fixture: Theo, with a draft that has one photo.
__all__ = ["seller"]

MESSAGE = MESSAGES["location"]
# 60 characters: a city of 56, a comma, a space and a state of 2.
LONGEST = f"{'S' * 56}, OR"
WRONG = ["x", "Salem", "Salem,", ", OR", "", " ", f"{'S' * 57}, OR"]


async def stored(db: AsyncSession, listing_id: int) -> str | None:
    await db.rollback()
    db.expire_all()
    location: str | None = await db.scalar(
        select(Listing.location).where(Listing.id == listing_id)
    )
    return location


def names_location(answer: dict[str, Any]) -> None:
    assert answer["fields"] == {"location": MESSAGE}
    assert answer["message"] == MESSAGE


async def test_a_draft_refuses_x_and_keeps_the_last_right_location(
    seller: Seller, db: AsyncSession
) -> None:
    assert (await seller.save(location="Salem, OR")).status_code == 200
    for wrong in WRONG:
        response = await seller.save(location=wrong)
        assert response.status_code == 422, (wrong, response.text)
        names_location(response.json())
    assert await stored(db, seller.draft) == "Salem, OR"


@pytest.mark.parametrize("good", ["Salem, OR", "Minneapolis, MN", LONGEST])
async def test_a_city_and_state_is_saved_and_shown_on_the_lot(
    client: AsyncClient, seller: Seller, good: str
) -> None:
    assert len(LONGEST) == 60
    assert (await seller.save(location=good)).status_code == 200
    assert (await seller.read())["location"] == good
    published = await client.post(f"{seller.path}/publish", headers=seller.headers)
    assert published.status_code == 200, published.text
    lot = await client.get(f"/api/lots/{published.json()['lot_number']}")
    assert lot.json()["location"] == good


async def test_publishing_refuses_a_draft_saved_with_x_before_the_rule(
    client: AsyncClient, seller: Seller, db: AsyncSession
) -> None:
    assert (await seller.save()).status_code == 200
    await db.execute(
        update(Listing).where(Listing.id == seller.draft).values(location="x")
    )
    await db.commit()
    refused(await seller.preview(), "location")
    published = await client.post(f"{seller.path}/publish", headers=seller.headers)
    refused(published, "location")
    await db.rollback()
    status = await db.scalar(select(Listing.status).where(Listing.id == seller.draft))
    assert status == "draft"


async def test_an_edit_before_the_first_bid_refuses_x_and_saves_nothing(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    for wrong in ("x", "", "L" * 61):
        response = await editor.save(location=wrong)
        assert response.status_code == 422, (wrong, response.text)
        names_location(response.json())
    assert await stored(db, editor.listing_id) == "Minneapolis, MN"
    assert (await editor.saved(location="Salem, OR"))["location"] == "Salem, OR"


async def test_a_listing_saved_before_the_rule_keeps_its_location(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    await db.execute(
        update(Listing).where(Listing.id == editor.listing_id).values(location="x")
    )
    await db.commit()
    lot = await client.get(f"/api/lots/{editor.lot_number}")
    assert lot.status_code == 200, lot.text
    assert lot.json()["location"] == "x"
    assert (await editor.read())["location"] == "x"
