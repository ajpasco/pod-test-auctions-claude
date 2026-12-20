"""Adding photos to a draft (REQ-2 AC1)."""

import asyncio
import io
import os
from collections.abc import AsyncIterator, Callable, Iterator
from datetime import timedelta
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pillow_heif
import pytest
from httpx import AsyncClient, Response
from PIL import Image
from procrastinate.testing import InMemoryConnector
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks
from app.accounts import csrf
from app.db.engine import make_engine, make_sessions
from app.db.models import Listing, ListingPhoto, User
from app.jobs import Job
from app.listings import photos
from app.settings import get_settings
from tests.support.accounts import add_user, sign_in
from tests.support.rows import every_row
from tests.support.servers import port, running, status, wait_until
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

pillow_heif.register_heif_opener()

Sessions = async_sessionmaker[AsyncSession]

MB = 1024 * 1024
STORAGE = f"http://127.0.0.1:{port(2)}"
PRIVATE = f"{STORAGE}/r2/{os.environ['R2_BUCKET']}/"
WRONG_FILE = "Use JPEG, PNG or HEIC files up to 10 MB."
NOT_FOUND = (
    404,
    {"code": "draft_not_found", "message": "That draft isn't in your account."},
)


@pytest.fixture(scope="module", autouse=True)
def storage() -> Iterator[None]:
    """The stand-in for R2 that `bin/dev` runs too."""
    with running("local"):
        wait_until(lambda: status(f"{STORAGE}/healthz") == 200)
        yield


@pytest.fixture
async def sessions() -> AsyncIterator[Sessions]:
    engine = make_engine(get_settings().database_url.get_secret_value())
    yield make_sessions(engine)
    await engine.dispose()


async def browser_of(db: AsyncSession, user: User) -> dict[str, str]:
    """The headers of the app's own page, with this person signed in."""
    cookie = (await sign_in(db, user))["Cookie"]
    return {
        "Origin": f"http://{os.environ['APP_HOST']}",
        "Cookie": cookie,
        "X-CSRF-Token": csrf.token_for(cookie.partition("=")[2]),
    }


@pytest.fixture
async def theo(db: AsyncSession) -> User:
    return await add_user(db, "Theo Lind")


class Seller:
    """What the sell page does for one person."""

    def __init__(self, client: AsyncClient, headers: dict[str, str]) -> None:
        self.client, self.headers = client, headers
        self.draft = 0

    async def start(self) -> dict[str, Any]:
        response = await self.client.post("/api/listing-drafts", headers=self.headers)
        assert response.status_code == 200, response.text
        answer: dict[str, Any] = response.json()
        self.draft = answer["id"]
        return answer

    @property
    def path(self) -> str:
        return f"/api/listings/{self.draft}/photos"

    async def ask(self, content_type: str = "image/jpeg", size: int = 1000) -> Response:
        return await self.client.post(
            self.path,
            json={"content_type": content_type, "size_bytes": size},
            headers=self.headers,
        )

    async def finish(self, photo_id: int) -> tuple[Response, InMemoryConnector]:
        queue = InMemoryConnector()
        with tasks.app.replace_connector(queue):
            response = await self.client.post(
                f"{self.path}/{photo_id}/uploaded", headers=self.headers
            )
        return response, queue

    async def add(self, file: bytes, content_type: str = "image/jpeg") -> int:
        """Adds a file as the picker does, and returns the photo's ID."""
        # The browser can be made to say anything about the file.
        asked = await self.ask(content_type, min(len(file), 10 * MB))
        assert asked.status_code == 201, asked.text
        assert (await send(asked, file, content_type)).status_code == 200
        photo_id: int = asked.json()["photo"]["id"]
        finished, _ = await self.finish(photo_id)
        assert finished.json() == {"id": photo_id, "state": "checking", "copies": None}
        return photo_id

    async def read(self) -> list[dict[str, Any]]:
        response = await self.client.get(self.path, headers=self.headers)
        assert response.status_code == 200, response.text
        shown: list[dict[str, Any]] = response.json()["photos"]
        draft = await self.client.get(
            f"/api/listing-drafts/{self.draft}", headers=self.headers
        )
        assert draft.json()["photos"] == shown
        return shown

    async def remove(self, photo_id: int) -> Response:
        return await self.client.delete(f"{self.path}/{photo_id}", headers=self.headers)


@pytest.fixture
async def seller(client: AsyncClient, db: AsyncSession, theo: User) -> Seller:
    seller = Seller(client, await browser_of(db, theo))
    await seller.start()
    return seller


async def check(sessions: Sessions, photo_id: int) -> str:
    """Runs the photo's task and returns how it ended. A sweep can run beside it."""
    done = await run_tasks(sessions, Job("check_photo", {"photo_id": photo_id}))
    return next(state for task, _, state in done if task == "check_photo")


async def send(asked: Response, file: bytes, content_type: str) -> httpx.Response:
    """Sends a file straight to the signed address."""
    async with AsyncClient() as browser:
        return await browser.put(
            asked.json()["upload_url"],
            content=file,
            headers={"Content-Type": content_type},
        )


def picture(
    kind: str = "JPEG", size: tuple[int, int] = (2400, 1800), **details: Any
) -> bytes:
    """A picture whose left half is red and right half blue."""
    image = Image.new("RGB", size, "red")
    image.paste("blue", (size[0] // 2, 0, size[0], size[1]))
    file = io.BytesIO()
    image.save(file, kind, **details)
    return file.getvalue()


async def copies_of(photo: dict[str, Any]) -> list[bytes]:
    """The photo's copies, as any browser gets them."""
    assert photo["state"] == "ready"
    async with AsyncClient() as browser:
        answers = [
            await browser.get(photo["copies"][name])
            for name in ("small_url", "medium_url", "large_url")
        ]
    assert {answer.status_code for answer in answers} == {200}
    assert {answer.headers["content-type"] for answer in answers} == {"image/webp"}
    return [answer.content for answer in answers]


def opened(file: bytes) -> Image.Image:
    return Image.open(io.BytesIO(file), formats=["WEBP"])


async def upload_key(db: AsyncSession, photo_id: int) -> str:
    await db.rollback()
    key = await db.scalar(
        select(ListingPhoto.upload_key).where(ListingPhoto.id == photo_id)
    )
    assert key
    return key


async def grow_old(db: AsyncSession, photo_id: int) -> None:
    await db.execute(
        update(ListingPhoto)
        .where(ListingPhoto.id == photo_id)
        .values(created_at=func.now() - timedelta(hours=1))
    )
    await db.commit()


async def test_a_seller_has_one_draft_and_keeps_it(
    client: AsyncClient, db: AsyncSession, theo: User
) -> None:
    seller = Seller(client, await browser_of(db, theo))
    answers = await asyncio.gather(*(seller.start() for _ in range(5)))
    assert {answer["id"] for answer in answers} == {seller.draft}
    assert answers[0] == {
        "id": seller.draft,
        **dict.fromkeys(
            [
                *("title", "description", "category", "location"),
                *("starting_price_cents", "length_days", "starts_at"),
            ]
        ),
        "photos": [],
    }
    (listing,) = (await db.scalars(select(Listing))).all()
    assert (listing.seller_id, listing.status) == (theo.id, "draft")


async def test_a_jpeg_a_png_and_a_heic_each_get_three_copies(
    seller: Seller, sessions: Sessions
) -> None:
    added = [
        await seller.add(picture("JPEG"), "image/jpeg"),
        await seller.add(picture("PNG"), "image/png"),
        await seller.add(picture("HEIF"), "image/heic"),
    ]
    assert [photo["state"] for photo in await seller.read()] == ["checking"] * 3

    await run_tasks(sessions, *(Job("check_photo", {"photo_id": id}) for id in added))
    shown = await seller.read()
    assert [photo["id"] for photo in shown] == added
    addresses = [url for photo in shown for url in photo["copies"].values()]
    assert len(set(addresses)) == 9
    for photo in shown:
        assert [opened(copy).size for copy in await copies_of(photo)] == [
            (400, 300),
            (800, 600),
            (1600, 1200),
        ]


async def test_finishing_starts_the_check_at_once(seller: Seller) -> None:
    asked = await seller.ask()
    photo_id = asked.json()["photo"]["id"]
    _, queue = await seller.finish(photo_id)
    assert [(job["task_name"], job["args"]) for job in queue.jobs.values()] == [
        ("check_photo", {"photo_id": photo_id})
    ]


@pytest.mark.parametrize(
    ("content_type", "size"),
    [
        ("application/pdf", 1000),
        ("", 1000),
        ("image/jpeg", 11 * MB),
        ("image/jpeg", 10 * MB + 1),
        ("image/jpeg", 0),
    ],
)
async def test_a_wrong_file_gets_the_message_and_no_address(
    seller: Seller, db: AsyncSession, content_type: str, size: int
) -> None:
    refused = await seller.ask(content_type, size)
    assert refused.status_code == 422
    assert refused.json()["message"] == WRONG_FILE
    assert "upload_url" not in refused.text
    assert (await db.scalars(select(ListingPhoto))).all() == []


async def test_the_address_is_signed_for_one_private_file_of_one_type(
    seller: Seller, db: AsyncSession
) -> None:
    asked = await seller.ask("image/png", 10 * MB)
    assert asked.status_code == 201
    address = urlsplit(asked.json()["upload_url"])
    key = await upload_key(db, asked.json()["photo"]["id"])
    assert asked.json()["upload_url"].startswith(f"{PRIVATE}{key}?")
    query = parse_qs(address.query)
    assert "content-type" in query["X-Amz-SignedHeaders"][0].split(";")
    assert int(query["X-Amz-Expires"][0]) <= 600
    assert query["X-Amz-Signature"]


def not_a_picture() -> bytes:
    return b"This is a text file.\n" * 50


def too_big() -> bytes:
    """A real JPEG, with more after its end."""
    return picture().ljust(10 * MB + 1, b"\0")


def cut_short() -> bytes:
    return picture("PNG")[:2000]


def avif() -> bytes:
    return picture("AVIF", (64, 48))


def gif() -> bytes:
    return picture("GIF", (64, 48))


def enormous() -> bytes:
    """A small file that would fill the memory once opened."""
    file = io.BytesIO()
    Image.new("1", (30_000, 30_000)).save(file, "PNG")
    return file.getvalue()


@pytest.mark.parametrize(
    "make", [not_a_picture, too_big, cut_short, avif, gif, enormous]
)
async def test_a_wrong_file_sent_straight_to_the_address_is_deleted(
    seller: Seller, db: AsyncSession, sessions: Sessions, make: Callable[[], bytes]
) -> None:
    photo_id = await seller.add(make())
    stored = PRIVATE + await upload_key(db, photo_id)
    assert status(stored) == 200
    for _ in range(2):
        assert await check(sessions, photo_id) == "succeeded"
        assert await seller.read() == [
            {"id": photo_id, "state": "refused", "copies": None}
        ]
        assert status(stored) == 404


async def test_a_file_of_exactly_10_mb_is_kept(
    seller: Seller, sessions: Sessions
) -> None:
    photo_id = await seller.add(picture().ljust(10 * MB, b"\0"))
    await check(sessions, photo_id)
    assert [photo["state"] for photo in await seller.read()] == ["ready"]


async def test_a_ninth_photo_is_refused(seller: Seller, db: AsyncSession) -> None:
    for _ in range(6):
        assert (await seller.ask()).status_code == 201
    # The last two places, and five requests for them at once.
    answers = await asyncio.gather(*(seller.ask() for _ in range(5)))
    assert sorted(answer.status_code for answer in answers) == [201, 201, 409, 409, 409]
    ninth = await seller.ask()
    assert (ninth.status_code, ninth.json()) == (
        409,
        {"code": "too_many_photos", "message": "Add 1 to 8 photos."},
    )
    shown = await seller.read()
    assert len(shown) == 8
    assert (await seller.remove(shown[0]["id"])).status_code == 204
    assert (await seller.ask()).status_code == 201


@pytest.mark.parametrize(
    ("kind", "content_type"), [("JPEG", "image/jpeg"), ("HEIF", "image/heic")]
)
async def test_copies_hold_no_location_and_stand_upright(
    seller: Seller, sessions: Sessions, kind: str, content_type: str
) -> None:
    details = Image.Exif()
    details[0x010F] = "A Camera"
    # Taken with the camera on its side: the left of the stored picture is the top.
    details[0x0112] = 6
    details[0x8825] = {1: "N", 2: (44.0, 58.0, 30.0), 3: "W", 4: (93.0, 15.0, 0.0)}
    place = b"<x:xmpmeta xmlns:x='adobe:ns:meta/'>44.975 -93.25</x:xmpmeta>"
    file = picture(kind, exif=details.tobytes(), xmp=place)
    assert b"A Camera" in file and place in file

    photo_id = await seller.add(file, content_type)
    await check(sessions, photo_id)
    (photo,) = await seller.read()
    for copy, width in zip(await copies_of(photo), (400, 800, 1600), strict=True):
        image = opened(copy)
        assert dict(image.getexif()) == {}
        assert not {"exif", "xmp"} & image.info.keys()
        assert b"A Camera" not in copy and b"44.975" not in copy
        assert image.size == (width, round(width * 4 / 3))
        red, _, blue = image.convert("RGB").getpixel((width // 2, 10))  # type: ignore[misc]
        assert red > 200 > blue
        red, _, blue = image.convert("RGB").getpixel((width // 2, width))  # type: ignore[misc]
        assert blue > 200 > red


async def test_a_small_or_very_tall_photo_is_never_enlarged(
    seller: Seller, sessions: Sessions
) -> None:
    for size in ((500, 400), (1000, 20_000)):
        await seller.add(picture("PNG", size), "image/png")
    await run_tasks(sessions, sweep=True)
    small, tall = await seller.read()
    assert [opened(copy).size for copy in await copies_of(small)] == [
        (400, 320),
        (500, 400),
        (500, 400),
    ]
    # WebP cannot hold more than 16,383 pixels a side.
    assert max(opened((await copies_of(tall))[2]).size) == 16_383


async def test_a_see_through_png_stays_see_through(
    seller: Seller, sessions: Sessions
) -> None:
    file = io.BytesIO()
    Image.new("RGBA", (900, 600), (0, 0, 0, 0)).save(file, "PNG")
    await seller.add(file.getvalue(), "image/png")
    await run_tasks(sessions, sweep=True)
    (photo,) = await seller.read()
    for copy in await copies_of(photo):
        assert opened(copy).convert("RGBA").getpixel((5, 5))[3] == 0  # type: ignore[index]


async def test_a_removed_photo_stays_gone_and_the_rest_keep_their_order(
    seller: Seller, db: AsyncSession, sessions: Sessions
) -> None:
    added = [await seller.add(picture(size=(600, 450))) for _ in range(3)]
    await run_tasks(sessions, sweep=True)
    second = (await seller.read())[1]
    files = [PRIVATE + await upload_key(db, added[1]), *second["copies"].values()]
    assert [status(file) for file in files] == [200] * 4

    assert (await seller.remove(added[1])).status_code == 204
    assert [photo["id"] for photo in await seller.read()] == [added[0], added[2]]
    assert [status(file) for file in files] == [404] * 4
    assert (await seller.remove(added[1])).status_code == 404

    # A new one goes to the end.
    added.append(await seller.add(picture(size=(600, 450))))
    assert [photo["id"] for photo in await seller.read()] == [
        added[0],
        added[2],
        added[3],
    ]
    assert (await seller.start())["photos"] == await seller.read()


async def test_a_photo_removed_during_its_check_leaves_no_copies(
    seller: Seller,
    db: AsyncSession,
    sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    photo_id = await seller.add(picture())
    stored: list[str] = []
    removed: list[int] = []
    store, loop = photos.store_copy, asyncio.get_running_loop()

    def store_then_remove(settings: Any, key: str, data: bytes) -> None:
        """Runs in the check's own thread, so the app can answer the seller meanwhile."""
        store(settings, key, data)
        stored.append(f"{os.environ['R2_PUBLIC_BASE_URL']}/{key}")
        if len(stored) == 3:
            answer = asyncio.run_coroutine_threadsafe(seller.remove(photo_id), loop)
            removed.append(answer.result(timeout=20).status_code)

    monkeypatch.setattr(photos, "store_copy", store_then_remove)
    await check(sessions, photo_id)
    assert (removed, len(stored)) == ([204], 3)
    assert [status(file) for file in stored] == [404] * 3
    assert await seller.read() == []


async def test_nobody_else_can_read_or_change_the_draft(
    client: AsyncClient, seller: Seller, db: AsyncSession
) -> None:
    photo_id = await seller.add(picture())
    priya = Seller(client, await browser_of(db, await add_user(db, "Priya Raman")))
    priya.draft = seller.draft
    before = await every_row(db)
    read = await client.get(
        f"/api/listing-drafts/{seller.draft}", headers=priya.headers
    )
    answers = [
        read,
        await client.get(seller.path, headers=priya.headers),
        await priya.ask(),
        (await priya.finish(photo_id))[0],
        await priya.remove(photo_id),
    ]
    assert [(each.status_code, each.json()) for each in answers] == [NOT_FOUND] * 5
    assert await every_row(db) == before

    # Not through a draft of their own either.
    await priya.start()
    for answer in ((await priya.finish(photo_id))[0], await priya.remove(photo_id)):
        assert answer.status_code == 404
    assert len(await seller.read()) == 1

    client.cookies.clear()
    assert (await client.get(seller.path)).status_code == 401


async def test_a_published_listing_is_not_a_draft(
    seller: Seller, db: AsyncSession, theo: User
) -> None:
    await db.execute(
        update(Listing).values(
            status="published",
            lot_number=2001,
            title="Leica M6 Classic",
            description="1986 body in black chrome.",
            category="Cameras",
            location="Minneapolis, MN",
            starting_price_cents=242_500,
            length_days=3,
            published_at=func.now(),
        )
    )
    await db.commit()
    refused = await seller.ask()
    assert (refused.status_code, refused.json()) == NOT_FOUND
    published = seller.draft
    assert (await seller.start())["id"] != published


@pytest.mark.parametrize(
    ("column", "value", "code"),
    [
        ("email_confirmed_at", None, "email_not_confirmed"),
        ("suspended_at", func.now(), "account_suspended"),
    ],
)
async def test_an_unconfirmed_or_suspended_person_cannot_start(
    client: AsyncClient,
    db: AsyncSession,
    theo: User,
    column: str,
    value: object,
    code: str,
) -> None:
    await db.execute(update(User).values({column: value}))
    await db.commit()
    headers = await browser_of(db, theo)
    refused = await client.post("/api/listing-drafts", headers=headers)
    assert (refused.status_code, refused.json()["code"]) == (403, code)
    assert (await db.scalars(select(Listing))).all() == []


async def test_checking_twice_gives_the_same_copies_and_one_row(
    seller: Seller, db: AsyncSession, sessions: Sessions
) -> None:
    photo_id = await seller.add(picture())

    async def check_at_once() -> None:
        async with sessions() as own:
            await photos.check(own, photo_id)

    await asyncio.gather(check_at_once(), check_at_once())
    (first,) = await seller.read()
    files, before = await copies_of(first), await every_row(db)
    for _ in range(2):
        await check(sessions, photo_id)
    (again,) = await seller.read()
    assert again == first
    assert await copies_of(again) == files
    assert await every_row(db) == before


async def test_the_sweep_checks_a_photo_whose_task_was_lost(
    seller: Seller, sessions: Sessions
) -> None:
    asked = await seller.ask()
    await send(asked, picture(), "image/jpeg")
    await run_tasks(sessions, sweep=True)
    assert [photo["state"] for photo in await seller.read()] == ["ready"]


async def test_an_upload_that_never_came_is_dropped_once_its_address_is_old(
    seller: Seller, db: AsyncSession, sessions: Sessions
) -> None:
    old = (await seller.ask()).json()["photo"]["id"]
    young = (await seller.ask()).json()["photo"]["id"]
    await grow_old(db, old)
    for _ in range(2):
        done = await run_tasks(sessions, sweep=True)
        assert {state for *_, state in done} == {"succeeded"}
        assert await seller.read() == [
            {"id": young, "state": "checking", "copies": None}
        ]


async def test_a_photo_waits_while_storage_does_not_answer(
    seller: Seller, sessions: Sessions, monkeypatch: pytest.MonkeyPatch
) -> None:
    photo_id = await seller.add(picture())
    with monkeypatch.context() as down:
        down.setattr(
            get_settings(), "local_services_url", f"http://127.0.0.1:{port(9)}"
        )
        assert await check(sessions, photo_id) == "failed"
    assert [photo["state"] for photo in await seller.read()] == ["checking"]
    await run_tasks(sessions, sweep=True)
    assert [photo["state"] for photo in await seller.read()] == ["ready"]
