"""A photo uploaded to a published listing after its first bid never joins the lot (REQ-2 AC2,
BUG-129): its check holds the auction, as asking for the address does, and when the hold refuses,
the photo's row and files are deleted. An Unsold or Cancelled listing takes no photo and loses
none."""

import asyncio
import os
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, ListingPhoto
from app.listings import photos
from tests.listings.test_editing import (
    Editor,
    assert_refused,
    bid_on,
    listed,
    sessions,
)
from tests.listings.test_photos import (
    PRIVATE,
    Sessions,
    check,
    picture,
    send,
    storage,
    upload_key,
)
from tests.support.servers import status

__all__ = ["sessions", "storage"]

pytestmark = pytest.mark.anyio

ENDED = "This auction has ended."


async def ask_and_send(client: AsyncClient, editor: Editor) -> int:
    """Asks for an upload address and sends the photo to it. Returns the photo's ID."""
    file = picture(size=(600, 450))
    asked = await client.post(
        editor.photos,
        json={"content_type": "image/jpeg", "size_bytes": len(file)},
        headers=editor.seller.headers,
    )
    assert asked.status_code == 201, asked.text
    assert (await send(asked, file, "image/jpeg")).status_code == 200
    photo_id: int = asked.json()["photo"]["id"]
    return photo_id


async def lot_photos(client: AsyncClient, editor: Editor) -> list[str]:
    lot = await client.get(f"/api/lots/{editor.lot_number}")
    assert lot.status_code == 200, lot.text
    return [photo["small_url"] for photo in lot.json()["photos"]]


async def photo_row(db: AsyncSession, photo_id: int) -> ListingPhoto | None:
    await db.rollback()
    return await db.scalar(select(ListingPhoto).where(ListingPhoto.id == photo_id))


async def test_a_photo_sent_after_the_first_bid_is_refused_and_deleted(
    client: AsyncClient, db: AsyncSession, sessions: Sessions
) -> None:
    editor = await listed(client, db)
    before = await lot_photos(client, editor)
    photo_id = await ask_and_send(client, editor)
    upload = PRIVATE + await upload_key(db, photo_id)
    assert status(upload) == 200

    assert (await bid_on(client, db, editor)).status_code == 201
    await check(sessions, photo_id)

    assert await photo_row(db, photo_id) is None
    assert status(upload) == 404
    assert [status(copy) for copy in copies_of(upload)] == [404] * 3
    assert await lot_photos(client, editor) == before
    assert photo_id not in [photo["id"] for photo in (await editor.read())["photos"]]


def copies_of(upload: str) -> list[str]:
    """The public addresses the photo's three copies would have."""
    name = upload.rsplit("/", 1)[-1]
    base = os.environ["R2_PUBLIC_BASE_URL"]
    return [f"{base}/photos/{name}/{width}.webp" for width in (400, 800, 1600)]


async def test_a_bid_that_lands_while_the_copies_are_made_still_refuses_the_photo(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    editor = await listed(client, db)
    before = await lot_photos(client, editor)
    photo_id = await ask_and_send(client, editor)
    upload = PRIVATE + await upload_key(db, photo_id)
    stored: list[str] = []
    bids: list[int] = []
    store, loop = photos.store_copy, asyncio.get_running_loop()

    def store_then_bid(settings: Any, key: str, data: bytes) -> None:
        """Runs in the check's own thread, so the app can take the bid meanwhile."""
        store(settings, key, data)
        stored.append(key)
        if len(stored) == 3:
            answer = asyncio.run_coroutine_threadsafe(bid_on(client, db, editor), loop)
            bids.append(answer.result(timeout=20).status_code)

    monkeypatch.setattr(photos, "store_copy", store_then_bid)
    await check(sessions, photo_id)
    assert (bids, len(stored)) == ([201], 3)
    assert await photo_row(db, photo_id) is None
    assert status(upload) == 404
    assert [status(copy) for copy in copies_of(upload)] == [404] * 3
    assert await lot_photos(client, editor) == before


async def test_a_photo_checked_before_the_first_bid_joins_the_lot(
    client: AsyncClient, db: AsyncSession, sessions: Sessions
) -> None:
    editor = await listed(client, db)
    before = await lot_photos(client, editor)
    photo_id = await ask_and_send(client, editor)
    await check(sessions, photo_id)
    row = await photo_row(db, photo_id)
    assert row is not None and row.small_key is not None
    after = await lot_photos(client, editor)
    assert len(after) == len(before) + 1
    assert after[-1].endswith(row.small_key)


@pytest.mark.parametrize("ended", ["unsold", "cancelled"])
async def test_an_ended_listing_takes_no_photo_and_loses_none(
    client: AsyncClient, db: AsyncSession, ended: str
) -> None:
    editor = await listed(client, db, photo_count=2)
    shown = (await editor.read())["photos"]
    await db.execute(
        update(Auction)
        .where(Auction.listing_id == editor.listing_id)
        .values(status=ended)
    )
    await db.commit()
    headers = editor.seller.headers
    added = await client.post(
        editor.photos,
        json={"content_type": "image/jpeg", "size_bytes": 1000},
        headers=headers,
    )
    assert_refused(added, 409, "auction_ended", ENDED)
    removed = await client.delete(f"{editor.photos}/{shown[0]['id']}", headers=headers)
    assert_refused(removed, 409, "auction_ended", ENDED)
    assert (await editor.read())["photos"] == shown
