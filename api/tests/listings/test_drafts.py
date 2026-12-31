"""Filling in a draft and previewing it (REQ-2 AC1, AC4)."""

import os
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import csrf
from app.db.models import Auction, Listing, ListingPhoto, User
from tests.support.accounts import add_user, sign_in
from tests.support.rows import every_row

pytestmark = pytest.mark.anyio

MESSAGES = {
    "photos": "Add 1 to 8 photos.",
    "title": "Enter a title of up to 80 characters.",
    "description": "Enter a description of up to 2,000 characters.",
    "category": "Choose a category.",
    "location": "Enter the item's city and state.",
    "starting_price_cents": "Enter a price from $1 to $10,000.",
    "length_days": "Choose a length.",
    "starts_at": "Choose a time within the next 7 days.",
}
WRONG_FILE = "Use JPEG, PNG or HEIC files up to 10 MB."
EMPTY: dict[str, Any] = {name: None for name in MESSAGES if name != "photos"}
LEICA: dict[str, Any] = {
    "title": "Leica M6 Classic",
    "description": "1986 body in black chrome.\nMeter tested, shutter serviced in 2024.",
    "category": "Cameras",
    "location": "Minneapolis, MN",
    "starting_price_cents": 242_500,
    "length_days": 3,
    "starts_at": None,
}
NOT_FOUND = (
    404,
    {"code": "draft_not_found", "message": "That draft isn't in your account."},
)


class Seller:
    """What the sell page does for one person."""

    def __init__(self, client: AsyncClient, headers: dict[str, str]) -> None:
        self.client, self.headers = client, headers
        self.draft = 0

    async def start(self) -> None:
        response = await self.client.post("/api/listing-drafts", headers=self.headers)
        assert response.status_code == 200, response.text
        self.draft = response.json()["id"]

    @property
    def path(self) -> str:
        return f"/api/listing-drafts/{self.draft}"

    async def save(self, **changes: Any) -> Response:
        return await self.client.put(
            self.path, json=LEICA | changes, headers=self.headers
        )

    async def read(self) -> dict[str, Any]:
        response = await self.client.get(self.path, headers=self.headers)
        assert response.status_code == 200, response.text
        answer: dict[str, Any] = response.json()
        return answer

    async def preview(self) -> Response:
        return await self.client.get(f"{self.path}/preview", headers=self.headers)


async def seller_for(client: AsyncClient, db: AsyncSession, user: User) -> Seller:
    cookie = (await sign_in(db, user))["Cookie"]
    return Seller(
        client,
        {
            "Origin": f"http://{os.environ['APP_HOST']}",
            "Cookie": cookie,
            "X-CSRF-Token": csrf.token_for(cookie.partition("=")[2]),
        },
    )


async def add_photo(
    db: AsyncSession, listing_id: int, position: int = 1, state: str = "ready"
) -> None:
    keys = [f"photos/{position}/{width}.webp" for width in (400, 800, 1600)]
    small, medium, large = keys if state == "ready" else (None, None, None)
    db.add(
        ListingPhoto(
            listing_id=listing_id,
            position=position,
            upload_key=f"uploads/{listing_id}-{position}",
            checked_at=None if state == "checking" else func.now(),
            small_key=small,
            medium_key=medium,
            large_key=large,
        )
    )
    await db.commit()


@pytest.fixture
async def seller(client: AsyncClient, db: AsyncSession) -> Seller:
    """Theo, with a draft that has one photo and nothing else."""
    seller = await seller_for(client, db, await add_user(db, "Theo Lind"))
    await seller.start()
    await add_photo(db, seller.draft)
    return seller


def refused(response: Response, *names: str) -> None:
    """Checks that each of these fields, and no other, got its message."""
    assert response.status_code == 422, response.text
    fields = {name: MESSAGES[name] for name in names}
    assert response.json()["fields"] == fields
    assert response.json()["message"] == fields[names[0]]


async def test_a_full_draft_is_saved_and_previewed(
    seller: Seller, db: AsyncSession
) -> None:
    await add_photo(db, seller.draft, 2)
    start = datetime.now(UTC).replace(microsecond=0) + timedelta(days=2)
    saved = await seller.save(starts_at=start.isoformat())
    assert saved.status_code == 200, saved.text

    preview = await seller.preview()
    assert preview.status_code == 200, preview.text
    shown = preview.json()
    assert datetime.fromisoformat(shown.pop("starts_at")) == start
    photos = shown.pop("photos")
    base = os.environ["R2_PUBLIC_BASE_URL"]
    assert [photo["copies"]["large_url"] for photo in photos] == [
        f"{base}/photos/1/1600.webp",
        f"{base}/photos/2/1600.webp",
    ]
    expected = {name: LEICA[name] for name in LEICA if name != "starts_at"}
    assert shown == {"id": seller.draft, **expected}
    # Still there after a reload.
    assert await seller.read() == preview.json()


async def test_starting_now_is_a_choice(seller: Seller) -> None:
    await seller.save()
    preview = await seller.preview()
    assert (preview.status_code, preview.json()["starts_at"]) == (200, None)


async def test_an_empty_draft_gets_every_message_and_no_preview(
    client: AsyncClient, db: AsyncSession
) -> None:
    seller = await seller_for(client, db, await add_user(db, "Theo Lind"))
    await seller.start()
    # An empty start means now, so it is never missing.
    refused(await seller.preview(), *(name for name in MESSAGES if name != "starts_at"))
    assert (await seller.save(**EMPTY)).status_code == 200
    refused(await seller.preview(), *(name for name in MESSAGES if name != "starts_at"))


@pytest.mark.parametrize("name", [name for name in EMPTY if name != "starts_at"])
async def test_a_draft_is_saved_with_one_gap_and_names_it(
    seller: Seller, name: str
) -> None:
    assert (await seller.save(**{name: None})).status_code == 200
    assert (await seller.read())[name] is None
    refused(await seller.preview(), name)


@pytest.mark.parametrize(
    ("name", "good", "wrong"),
    [
        ("title", ["L", "é" * 80], ["L" * 81, "", "   "]),
        ("description", ["L" * 2000], ["L" * 2001, "", "\n"]),
        ("location", [f"{'L' * 56}, OR"], ["L" * 61, "", " "]),
        ("starting_price_cents", [100, 1_000_000], [99, 1_000_001, "abc", 500.5, -100]),
        ("category", ["Other"], ["Boats", "cameras", ""]),
        ("length_days", [1, 3, 5, 7], [0, 2, 8, "week"]),
        ("starts_at", [None], ["", "tomorrow", "2026-12-20T19:05"]),
        # What the database cannot hold or give back.
        ("title", [], ["Leica\x00"]),
        ("description", [], ["Leica\x00"]),
        ("location", [], ["Leica\x00"]),
        (
            "starts_at",
            [],
            ["0001-01-01T00:00:00+14:00", "9999-12-31T23:59:59-12:00"],
        ),
    ],
)
async def test_each_field_keeps_to_its_rule(
    seller: Seller, name: str, good: list[Any], wrong: list[Any]
) -> None:
    for value in good:
        assert (await seller.save(**{name: value})).status_code == 200
        assert (await seller.read())[name] == value
        assert (await seller.preview()).status_code == 200
    before = await seller.read()
    for value in wrong:
        refused(await seller.save(**{name: value}), name)
    assert await seller.read() == before


@pytest.mark.parametrize(
    ("from_now", "passes"),
    [
        (timedelta(minutes=-1), False),
        (timedelta(minutes=1), True),
        (timedelta(days=7), True),
        (timedelta(days=7, minutes=1), False),
    ],
)
async def test_a_set_start_is_within_7_days(
    seller: Seller, db: AsyncSession, from_now: timedelta, passes: bool
) -> None:
    now = await db.scalar(select(func.clock_timestamp()))
    assert now
    start = now + from_now
    # The draft keeps a wrong start, so it never turns into "now".
    assert (await seller.save(starts_at=start.isoformat())).status_code == 200
    assert datetime.fromisoformat((await seller.read())["starts_at"]) == start
    preview = await seller.preview()
    if passes:
        assert preview.status_code == 200
    else:
        refused(preview, "starts_at")


async def test_every_photo_is_ready_before_a_preview(
    seller: Seller, db: AsyncSession
) -> None:
    await seller.save()
    await add_photo(db, seller.draft, 2, "checking")
    preview = await seller.preview()
    assert (preview.status_code, preview.json()["fields"]) == (
        422,
        {"photos": "Wait until every photo is added."},
    )
    await add_photo(db, seller.draft, 3, "refused")
    preview = await seller.preview()
    assert (preview.status_code, preview.json()["fields"]) == (
        422,
        {"photos": WRONG_FILE},
    )


async def test_nobody_else_can_open_or_change_the_draft(
    client: AsyncClient, seller: Seller, db: AsyncSession
) -> None:
    await seller.save()
    priya = await seller_for(client, db, await add_user(db, "Priya Raman"))
    priya.draft = seller.draft
    before = await every_row(db)
    for answer in (
        await client.get(priya.path, headers=priya.headers),
        await priya.preview(),
        await priya.save(title="Mine now"),
    ):
        assert (answer.status_code, answer.json()) == NOT_FOUND
    no_token = {**seller.headers, "X-CSRF-Token": "made-up"}
    answer = await client.put(seller.path, json=LEICA, headers=no_token)
    assert answer.status_code == 403
    assert await every_row(db) == before


async def test_a_draft_is_not_public(
    client: AsyncClient, seller: Seller, db: AsyncSession
) -> None:
    await seller.save()
    assert (await seller.preview()).status_code == 200
    await db.rollback()
    (listing,) = (await db.scalars(select(Listing))).all()
    assert (listing.status, listing.lot_number, listing.published_at) == (
        "draft",
        None,
        None,
    )
    assert (await db.scalars(select(Auction))).all() == []

    client.cookies.clear()
    for path in (seller.path, f"{seller.path}/preview"):
        assert (await client.get(path)).status_code == 401
    for path in ("/api/lots?q=Leica", f"/api/lots/{seller.draft}"):
        assert "Leica" not in (await client.get(path)).text


async def test_a_suspended_seller_cannot_save_or_preview(
    seller: Seller, db: AsyncSession
) -> None:
    theo = (await db.scalars(select(User))).one()
    theo.suspended_at = func.now()
    await db.commit()
    for answer in (await seller.save(), await seller.preview()):
        assert answer.json()["code"] == "account_suspended"
