"""The seven categories, and the ten old names the API still takes for one release (REQ-28 AC6,
REQ-31 AC1)."""

from typing import Any, get_args

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Listing, User
from app.schemas.listings import Category
from app.seed import sample
from tests.listings.test_drafts import Seller, add_photo, seller_for
from tests.listings.test_editing import listed
from tests.listings.test_filters import lot
from tests.support.accounts import add_user

pytestmark = pytest.mark.anyio

SEVEN = ["Watches", "Cameras", "Design", "Fashion", "Cars", "Music", "Other"]
# Each old name and the new one it maps to, as the PRD's "Categories" assumption says.
OLD = {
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
CHOOSE = "Choose a category."


@pytest.fixture
async def seller(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lind")


async def browse(client: AsyncClient, **params: object) -> dict[str, Any]:
    response = await client.get("/api/lots", params=params)
    assert response.status_code == 200, response.text
    found: dict[str, Any] = response.json()
    return found


async def drafting(client: AsyncClient, db: AsyncSession) -> Seller:
    seller = await seller_for(client, db, await add_user(db, "Ada Moss"))
    await seller.start()
    await add_photo(db, seller.draft)
    return seller


def test_the_one_list_is_the_seven_in_order() -> None:
    assert list(get_args(Category)) == SEVEN


async def test_select_music_brings_the_former_audio_and_instruments_lots(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await lot(db, seller, 2001, category="Music")
    await lot(db, seller, 2002, category="Music")
    await lot(db, seller, 2003, category="Design")
    found = await browse(client, category="Music")
    assert sorted(card["lot_number"] for card in found["lots"]) == [2001, 2002]


async def test_fashion_starts_empty(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    for number, category in enumerate(SEVEN, start=2001):
        if category != "Fashion":
            await lot(db, seller, number, category=category)
    found = await browse(client, category="Fashion")
    assert (found["total"], found["lots"]) == (0, [])


@pytest.mark.parametrize(("old", "new"), OLD.items())
async def test_an_old_name_on_a_draft_is_saved_as_its_new_name(
    client: AsyncClient, db: AsyncSession, old: str, new: str
) -> None:
    seller = await drafting(client, db)
    saved = await seller.save(category=old)
    assert saved.status_code == 200, saved.text
    assert saved.json()["category"] == new
    assert (await seller.read())["category"] == new
    stored = await db.scalar(select(Listing.category).where(Listing.id == seller.draft))
    assert stored == new


async def test_audio_is_saved_as_music_and_lighting_filters_design(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    """The matrix's worked case: writes and the filter take old names, answers give new ones."""
    editor = await listed(client, db, name="Ada Moss")
    saved = await editor.saved(category="Audio")
    assert saved["category"] == "Music"
    lot_view = await client.get(f"/api/lots/{editor.lot_number}")
    assert lot_view.json()["category"] == "Music"

    await lot(db, seller, 2001, category="Design")
    await lot(db, seller, 2002, category="Cameras")
    found = await browse(client, category="Lighting")
    assert [card["lot_number"] for card in found["lots"]] == [2001]
    assert "Lighting" not in str(found) and "Audio" not in str(found)


@pytest.mark.parametrize("name", ["Boats", "cameras", "design", "", "Fashions"])
async def test_a_name_that_was_never_a_category_is_refused(
    client: AsyncClient, db: AsyncSession, name: str
) -> None:
    seller = await drafting(client, db)
    response = await seller.save(category=name)
    assert response.status_code == 422, response.text
    assert response.json()["fields"] == {"category": CHOOSE}


async def test_a_live_listing_refuses_a_name_that_was_never_a_category(
    client: AsyncClient, db: AsyncSession
) -> None:
    editor = await listed(client, db)
    response = await editor.save(category="Boats")
    assert response.status_code == 422, response.text
    assert response.json()["fields"] == {"category": CHOOSE}


async def test_the_browse_filter_refuses_a_name_that_was_never_a_category(
    client: AsyncClient,
) -> None:
    response = await client.get("/api/lots", params={"category": "Boats"})
    assert response.status_code == 422, response.text


async def test_searching_design_finds_the_former_furniture_lighting_and_art_lots(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.seed.listings._store_photos", lambda settings: None)
    await sample.main()
    found = await browse(client, search="Design")
    assert sorted(card["title"] for card in found["lots"]) == [
        "1958 Hans Wegner Papa Bear chair and ottoman in the original wool",
        "Eames lounge chair and ottoman",
        "Noguchi Akari floor lamp",
        "Signed abstract screen print, 1969",
    ]
    closed = await browse(client, search="Design", show="closed")
    assert [card["title"] for card in closed["lots"]] == ["Paper table lamp, 1970s"]


async def test_every_sample_lot_has_one_of_the_seven(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.seed.listings._store_photos", lambda settings: None)
    await sample.main()
    found = dict(
        (await db.execute(select(Listing.title, Listing.category))).tuples().all()
    )
    assert found
    assert set(found.values()) <= set(SEVEN)
    assert "Fashion" not in found.values()
    assert found["Eames lounge chair and ottoman"] == "Design"
    assert found["1964 Gibson ES-335"] == "Music"
    assert found["Braun T3 pocket radio"] == "Music"
    assert found["Technics SL-1200 MK2"] == "Music"
    assert found["1974 Colnago Super road bike"] == "Other"
    assert found["1982 Masi Gran Criterium"] == "Other"
    assert found["Noguchi Akari floor lamp"] == "Design"
    assert found["Signed abstract screen print, 1969"] == "Design"
    assert found["1989 Porsche 911 Turbo"] == "Cars"


def test_the_load_test_kinds_use_the_seven() -> None:
    from app.seed.load_test import KINDS

    assert {category for category, _, _ in KINDS} <= set(SEVEN)
