"""Searching the catalog (REQ-6 AC1, AC5, REQ-16 AC4)."""

import time
from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Listing, User
from app.seed import load_test
from tests.listings.test_browse import browse, numbers
from tests.listings.test_filters import lot
from tests.support.accounts import add_user

pytestmark = pytest.mark.anyio


@pytest.fixture
async def seller(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lind")


async def listed(
    db: AsyncSession,
    seller: User,
    number: int,
    *,
    title: str = "Plain object",
    description: str = "Nothing to say.",
    location: str = "Austin, TX",
    **auction: object,
) -> None:
    """A published lot whose words are only the ones given, unless the test adds its own."""
    made = await lot(db, seller, number, **auction)  # type: ignore[arg-type]
    await db.execute(
        update(Listing)
        .where(Listing.id == made.listing_id)
        .values(title=title, description=description, location=location)
    )
    await db.commit()


async def test_a_word_from_each_searched_field_finds_the_lot(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await listed(db, seller, 2001, title="Leica M6 Classic")
    await listed(db, seller, 2002, description="Body in black chrome.")
    await listed(db, seller, 2003, category="Watches")
    await listed(db, seller, 2004, location="Portland, OR")
    await listed(db, seller, 2005)
    for search, expected in (
        ("Leica", [2001]),
        ("leica", [2001]),
        ("chrome", [2002]),
        ("watches", [2003]),
        ("Portland", [2004]),
        # More than one word finds lots with every word.
        ("leica classic", [2001]),
        ("leica portland", []),
    ):
        found = await browse(client, search=search)
        assert numbers(found) == expected, search
        assert found["total"] == len(expected), search


async def test_a_lot_number_brings_back_that_lot(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    for number in (2001, 2002, 2003):
        await listed(db, seller, number)
    assert numbers(await browse(client, search="2002")) == [2002]
    assert numbers(await browse(client, search=" 2003 ")) == [2003]


async def test_a_search_in_closed_finds_only_closed_lots(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await listed(db, seller, 2001, title="Leica M3")
    await listed(
        db, seller, 2002, title="Leica M2", status="sold", ends_in=timedelta(days=-1)
    )
    await listed(db, seller, 2003, title="Leica IIIf", status="scheduled")
    await listed(
        db, seller, 2004, title="Nikon F", status="unsold", ends_in=timedelta(days=-1)
    )
    found = await browse(client, show="closed", search="leica")
    assert numbers(found) == [2002]
    assert {card["status"] for card in found["lots"]} == {"sold"}
    assert numbers(await browse(client, show="scheduled", search="leica")) == [2003]
    assert numbers(await browse(client, search="leica")) == [2001]


async def test_a_search_combines_with_a_category_and_a_price_bound(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await listed(db, seller, 2001, title="Leica M6", price=500_00)
    await listed(db, seller, 2002, title="Leica M6", price=5_000_00)
    await listed(
        db, seller, 2003, title="Leica watch", price=500_00, category="Watches"
    )
    await listed(db, seller, 2004, title="Nikon F", price=500_00)
    found = await browse(
        client, search="leica", category="Cameras", highest_price_cents=1_000_00
    )
    assert numbers(found) == [2001]
    assert found["total"] == 1


@pytest.mark.parametrize("search", ["   ", '"', '""', "%", "'; --", "%'\"; -- _"])
async def test_odd_text_gives_no_error_and_lists_nothing_unexpected(
    client: AsyncClient, db: AsyncSession, seller: User, search: str
) -> None:
    await listed(db, seller, 2001, title="Leica M6")
    await listed(db, seller, 2002, title="Nikon F")
    found = await browse(client, search=search)
    # Only spaces is no search at all. The rest match no word of any lot.
    expected = [2001, 2002] if not search.strip() else []
    assert sorted(numbers(found)) == expected
    assert found["total"] == len(expected)


async def test_a_word_nothing_matches_gives_an_empty_page(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    await listed(db, seller, 2001, title="Leica M6")
    found = await browse(client, search="chrome espresso machine")
    assert (found["lots"], found["total"]) == ([], 0)
    assert (found["page"], found["pages"]) == (1, 1)


async def test_a_drafts_title_is_not_found(
    client: AsyncClient, db: AsyncSession, seller: User
) -> None:
    db.add(Listing(seller_id=seller.id, title="Secret Rolleiflex", category="Cameras"))
    await db.commit()
    await listed(db, seller, 2001, title="Public Rolleicord")
    for show in ("live", "ending_soon", "scheduled", "closed"):
        assert numbers(await browse(client, show=show, search="rolleiflex")) == [], show
    assert numbers(await browse(client, search="rolleicord")) == [2001]


async def test_95_percent_of_50_searches_answer_within_a_second_across_100000_listings(
    client: AsyncClient, db: AsyncSession
) -> None:
    """REQ-16 AC4, with the listings `python -m app.seed --load-test` adds."""
    await load_test.main()
    assert await db.scalar(select(func.count()).select_from(Listing)) >= 100_000
    # A second run adds nothing.
    await load_test.main()
    assert await db.scalar(select(func.count()).select_from(Listing)) < 200_000

    words = ["camera", "leica", "watch", "chair", "lamp", "guitar", "bicycle", "print"]
    places = ["portland", "chicago", "austin", "denver", "boston"]
    searches: list[dict[str, object]] = []
    for index in range(50):
        params: dict[str, object] = {"search": words[index % len(words)]}
        if index % 5 == 1:
            params["search"] = (
                f"{words[index % len(words)]} {places[index % len(places)]}"
            )
        if index % 5 == 2:
            params["search"] = str(load_test.FIRST_NUMBER + index * 1_999)
        if index % 5 == 3:
            params["show"] = ("closed", "scheduled", "ending_soon")[index % 3]
        if index % 5 == 4:
            params.update(
                category="Cameras", highest_price_cents=2_600_00, sort="most_bids"
            )
        if index % 7 == 0:
            params["page"] = 3
        searches.append(params)

    took = []
    for params in searches:
        started = time.perf_counter()
        found = await browse(client, **params)
        took.append(time.perf_counter() - started)
        assert found["total"] >= 0
    # Each word is somewhere in the listings.
    assert (await browse(client, search="leica"))["total"] > 0
    took.sort()
    assert took[47] < 1.0, f"the 48th fastest of 50 took {took[47]:.2f} seconds"
