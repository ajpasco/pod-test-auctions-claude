"""A signed-in bidder's own status over /ws (REQ-5 AC1, AC5).

The browser asks `POST /api/live-tickets` for a ticket and sends it in its first message:
`{"lots": [...], "ticket": "..."}`. A ticket works once, for one minute. With it, the API also
follows the live lots the person has bid on, and their messages for those lots add `standing`
("leading" or "outbid") and the lot's `title`. Anyone else gets the public message only.
"""

import asyncio
import hashlib
import json
import os
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import text
from websockets.asyncio.client import connect

from app.accounts import csrf
from app.accounts.sessions import end_all
from app.db.models import LiveTicket, User
from app.live import viewers
from tests.live import test_live
from tests.live.test_live import FIELDS, Viewer, app_origin, bid, publish
from tests.support.accounts import sign_in
from tests.support.servers import port

pytestmark = pytest.mark.anyio

OWN_FIELDS = FIELDS | {"standing", "title"}
# What a page is sent when a notice of its person's is written (STR-71).
NOTICES = {"notices": True}

# The live tests' own fixtures: an API copy in this process, and six accounts.
copy = test_live.copy
people = test_live.people


async def headers_of(db: AsyncSession, user: User) -> dict[str, str]:
    cookie = (await sign_in(db, user))["Cookie"]
    return {
        "Origin": f"http://{os.environ['APP_HOST']}",
        "Cookie": cookie,
        "X-CSRF-Token": csrf.token_for(cookie.partition("=")[2]),
    }


async def ticket_for(client: AsyncClient, db: AsyncSession, user: User) -> str:
    answer = await client.post("/api/live-tickets", headers=await headers_of(db, user))
    assert answer.status_code == 201, answer.text
    ticket: str = answer.json()["ticket"]
    return ticket


@asynccontextmanager
async def page(ticket: str | None, *lots: int) -> AsyncIterator[Viewer]:
    """An open page that has sent its first message, with the ticket if there is one."""
    async with connect(
        f"ws://127.0.0.1:{port(4)}/ws",
        origin=app_origin(),  # type: ignore[arg-type]
        open_timeout=5,
    ) as socket:
        first: dict[str, Any] = {"lots": list(lots)}
        if ticket is not None:
            first["ticket"] = ticket
        await socket.send(json.dumps(first))
        yield Viewer(socket)


async def messages_for(viewer: Viewer, seconds: float) -> list[dict[str, Any]]:
    return [message for _, message in await viewer.all_for(seconds)]


async def until(
    viewer: Viewer, lot: int, standing: str, seconds: float = 1.0
) -> dict[str, Any]:
    """The first message about `lot` with this standing, within `seconds`. The bell's sign that
    a notice was written (STR-71) is passed over."""
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        message = await viewer.next(left)
        if message == NOTICES:
            continue
        if message["lot_number"] == lot and message.get("standing") == standing:
            return message
    raise AssertionError(f"lot {lot} did not become {standing} in {seconds}s")


async def test_a_ticket_is_made_for_a_signed_in_person_only(
    client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    answer = await client.post(
        "/api/live-tickets", headers=await headers_of(db, people["Priya Raman"])
    )
    assert answer.status_code == 201
    body = answer.json()
    assert len(body["ticket"]) >= 32
    left = datetime.fromisoformat(body["expires_at"]) - datetime.now().astimezone()
    assert timedelta(seconds=50) < left <= timedelta(seconds=61)
    # Only its hash is kept.
    stored = await db.get(
        LiveTicket, hashlib.sha256(body["ticket"].encode()).hexdigest()
    )
    assert stored is not None and stored.user_id == people["Priya Raman"].id
    signed_out = await client.post(
        "/api/live-tickets", headers={"Origin": f"http://{os.environ['APP_HOST']}"}
    )
    assert signed_out.status_code == 401


async def test_outbid_while_on_the_lot_changes_the_status_within_a_second(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    await bid(db, auction, priya, 12_000_00)
    async with page(await ticket_for(client, db, priya), 2001) as viewer:
        first = await until(viewer, 2001, "leading")
        assert set(first) == OWN_FIELDS
        assert first["title"] == "Lot 2001"
        outbid_at = time.monotonic()
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        message = await until(viewer, 2001, "outbid")
        assert time.monotonic() - outbid_at < 1
        assert message["bid_count"] == 2


async def test_outbid_on_a_lot_the_page_does_not_show_still_reaches_them(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    theo = people["Theo Lind"]
    bid_on = await publish(db, theo, 2001)
    await publish(db, theo, 2002)
    priya = people["Priya Raman"]
    await bid(db, bid_on, priya, 12_000_00)
    # The page shows lot 2002 only, or no lot at all.
    for turn, shown in enumerate(((2002,), ())):
        async with page(await ticket_for(client, db, priya), *shown) as viewer:
            await until(viewer, 2001, "leading")
            await bid(db, bid_on, people["Sam Ortiz"], 20_000_00 + turn * 40_000_00)
            assert (await until(viewer, 2001, "outbid"))["title"] == "Lot 2001"
            await bid(db, bid_on, priya, 40_000_00 + turn * 40_000_00)
            await until(viewer, 2001, "leading")


async def test_a_leader_raising_their_own_maximum_stays_leading(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    await bid(db, auction, people["Sam Ortiz"], 11_000_00)
    await bid(db, auction, priya, 12_000_00)
    async with page(await ticket_for(client, db, priya), 2001) as viewer:
        await until(viewer, 2001, "leading")
        await bid(db, auction, priya, 30_000_00)
        got = await messages_for(viewer, 1.0)
        assert got
        assert {message["standing"] for message in got} == {"leading"}


async def test_outbid_on_two_lots_at_once_sends_both(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    theo, priya, sam = people["Theo Lind"], people["Priya Raman"], people["Sam Ortiz"]
    one, two = await publish(db, theo, 2001), await publish(db, theo, 2002)
    await bid(db, one, priya, 12_000_00)
    await bid(db, two, priya, 12_000_00)
    async with page(await ticket_for(client, db, priya)) as viewer:
        first = await messages_for(viewer, 0.5)
        assert {(m["lot_number"], m["standing"]) for m in first} == {
            (2001, "leading"),
            (2002, "leading"),
        }
        await bid(db, one, sam, 20_000_00)
        await bid(db, two, sam, 20_000_00)
        got = [m for m in await messages_for(viewer, 1.0) if m != NOTICES]
        assert {(m["lot_number"], m["standing"]) for m in got} == {
            (2001, "outbid"),
            (2002, "outbid"),
        }


async def test_a_used_expired_or_made_up_ticket_gets_public_updates_only(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    await bid(db, auction, priya, 12_000_00)
    used = await ticket_for(client, db, priya)
    async with page(used, 2001) as viewer:
        await until(viewer, 2001, "leading")
    expired = "an-expired-ticket-of-forty-three-characters"
    db.add(
        LiveTicket(
            token_hash=hashlib.sha256(expired.encode()).hexdigest(),
            user_id=priya.id,
            expires_at=func.now() - timedelta(seconds=1),
        )
    )
    await db.commit()
    for turn, ticket in enumerate((used, expired, "made-up", "", "x" * 200)):
        async with page(ticket, 2001) as viewer:
            first = await viewer.next()
            assert set(first) == FIELDS, ticket
            # Each bid tops the last bidder's maximum, so the API accepts it.
            bidder = people[("Sam Ortiz", "Kai Berg")[turn % 2]]
            await bid(db, auction, bidder, 20_000_00 * (turn + 1))
            assert set(await viewer.next()) == FIELDS, ticket


async def test_a_ticket_after_the_first_message_is_not_taken(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    await bid(db, auction, priya, 12_000_00)
    ticket = await ticket_for(client, db, priya)
    async with page(None, 2001) as viewer:
        assert set(await viewer.next()) == FIELDS
        await viewer.socket.send(json.dumps({"lots": [2001], "ticket": ticket}))
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        for message in await messages_for(viewer, 1.0):
            assert set(message) == FIELDS
    # It was not used up either.
    async with page(ticket, 2001) as viewer:
        await until(viewer, 2001, "outbid")


async def test_another_person_on_the_same_lot_gets_no_status_that_is_not_theirs(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    priya, ana = people["Priya Raman"], people["Ana Wu"]
    await bid(db, auction, priya, 12_000_00)
    async with (
        page(await ticket_for(client, db, priya), 2001) as hers,
        page(await ticket_for(client, db, ana), 2001) as other,
        page(None, 2001) as visitor,
    ):
        await until(hers, 2001, "leading")
        assert set(await other.next()) == FIELDS
        assert set(await visitor.next()) == FIELDS
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        await until(hers, 2001, "outbid")
        for viewer in (other, visitor):
            for message in await messages_for(viewer, 0.6):
                assert set(message) == FIELDS


async def test_a_seller_gets_no_status_on_their_own_lot(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    theo = people["Theo Lind"]
    auction = await publish(db, theo, 2001)
    async with page(await ticket_for(client, db, theo), 2001) as viewer:
        assert set(await viewer.next()) == FIELDS
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        assert set(await viewer.next()) == FIELDS


async def test_a_session_ended_elsewhere_stops_the_status(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    """Signing out in another tab, or a password reset, ends the session the ticket came from.
    The open page then gets the public messages only, within a few seconds."""
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    await bid(db, auction, priya, 12_000_00)
    headers = await headers_of(db, priya)
    answer = await client.post("/api/live-tickets", headers=headers)
    async with page(answer.json()["ticket"], 2001) as viewer:
        await until(viewer, 2001, "leading")
        signed_out = await client.post("/api/auth/sign-out", headers=headers)
        assert signed_out.status_code == 204
        # The lot is sent again without the standing, so the page stops showing it.
        await viewer.all_for(viewers.RECHECK + 1)
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        got = await messages_for(viewer, 1.0)
        assert got
        for message in got:
            assert set(message) == FIELDS


async def test_a_session_ended_elsewhere_stops_the_status_before_the_next_recheck(
    copy: FastAPI,
    client: AsyncClient,
    db: AsyncSession,
    people: dict[str, User],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A sign-out in another tab, or a password reset's `end_all`, reaches every open page at
    once, not at the next recheck (BUG-153)."""
    monkeypatch.setattr(viewers, "RECHECK", 60.0)
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    await bid(db, auction, priya, 12_000_00)
    for turn in range(2):
        headers = await headers_of(db, priya)
        answer = await client.post("/api/live-tickets", headers=headers)
        async with page(answer.json()["ticket"], 2001) as viewer:
            await until(viewer, 2001, "leading" if turn == 0 else "outbid")
            if turn == 0:
                signed_out = await client.post("/api/auth/sign-out", headers=headers)
                assert signed_out.status_code == 204
            else:
                await end_all(db, priya.id)
                await db.commit()
            # The lot is sent again without the standing, long before a recheck.
            assert set(await viewer.next(1.0)) == FIELDS
            bidder = people[("Sam Ortiz", "Kai Berg")[turn]]
            await bid(db, auction, bidder, 20_000_00 * (turn + 1))
            got = await messages_for(viewer, 1.0)
            assert got
            for message in got:
                assert set(message) == FIELDS


async def test_a_recheck_that_fails_for_any_reason_drops_the_status(
    copy: FastAPI,
    client: AsyncClient,
    db: AsyncSession,
    people: dict[str, User],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An error other than the database's ends the recheck loop. The page then gets the public
    messages only, as nothing would stop the standing after a sign-out (BUG-153)."""

    async def broken(self: object) -> None:
        raise RuntimeError("not a database error")

    monkeypatch.setattr(viewers, "RECHECK", 0.1)
    monkeypatch.setattr(viewers._Page, "recheck", broken)
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    await bid(db, auction, priya, 12_000_00)
    async with page(await ticket_for(client, db, priya), 2001) as viewer:
        await until(viewer, 2001, "leading")
        await viewer.all_for(0.5)
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        got = await messages_for(viewer, 1.0)
        assert got
        for message in got:
            assert set(message) == FIELDS


async def test_a_session_ended_while_the_page_connects_stops_the_status_at_once(
    copy: FastAPI,
    client: AsyncClient,
    db: AsyncSession,
    people: dict[str, User],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A sign-out that commits after the page's session is read, but before the page follows
    its lots, still reaches the page before the next recheck (BUG-153)."""
    monkeypatch.setattr(viewers, "RECHECK", 60.0)
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    await bid(db, auction, priya, 12_000_00)
    read_own = viewers.state.own_auctions
    signed_out = False

    async def sign_out_first(session: AsyncSession, user_id: int) -> set[int]:
        nonlocal signed_out
        if not signed_out:
            signed_out = True
            async with copy.state.sessions() as elsewhere:
                await end_all(elsewhere, user_id)
                await elsewhere.commit()
            # Long enough for the notice to reach this copy's hub.
            await asyncio.sleep(0.3)
        return await read_own(session, user_id)

    monkeypatch.setattr("app.live.state.own_auctions", sign_out_first)
    async with page(await ticket_for(client, db, priya), 2001) as viewer:
        await until(viewer, 2001, "leading")
        assert signed_out
        # The lot is sent again without the standing, long before a recheck.
        assert set(await viewer.next(1.0)) == FIELDS
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        got = await messages_for(viewer, 1.0)
        assert got
        for message in got:
            assert set(message) == FIELDS


async def test_a_session_ended_while_the_listener_is_down_stops_the_status_at_once(
    copy: FastAPI,
    client: AsyncClient,
    db: AsyncSession,
    people: dict[str, User],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A sign-out whose notice is lost while the copy's listener reconnects still reaches the
    page as soon as the listener is back, before the next recheck (BUG-153)."""
    monkeypatch.setattr(viewers, "RECHECK", 60.0)
    monkeypatch.setattr("app.live.listener.RETRY_WAIT", 1.5)
    listening = text(
        "SELECT pid FROM pg_stat_activity WHERE datname = current_database()"
        " AND query LIKE 'LISTEN %' AND pid <> pg_backend_pid()"
    )
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    await bid(db, auction, priya, 12_000_00)
    async with page(await ticket_for(client, db, priya), 2001) as viewer:
        await until(viewer, 2001, "leading")
        pids = (await db.scalars(listening)).all()
        assert pids
        for pid in pids:
            # Waits up to 5 seconds for that listener's connection to end.
            stop = text("SELECT pg_terminate_backend(:pid, 5000)").bindparams(pid=pid)
            assert await db.scalar(stop)
        await db.commit()
        await end_all(db, priya.id)
        await db.commit()
        # The sign-out committed while no one was listening.
        assert not (await db.scalars(listening)).all()
        # Once the listener is back, the lot comes without the standing, before a recheck.
        end = time.monotonic() + 4.0
        while set(await viewer.next(end - time.monotonic())) != FIELDS:
            pass
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        got = await messages_for(viewer, 1.0)
        assert got
        for message in got:
            assert set(message) == FIELDS


async def test_a_ticket_whose_session_has_ended_gets_public_updates_only(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    await bid(db, auction, priya, 12_000_00)
    headers = await headers_of(db, priya)
    answer = await client.post("/api/live-tickets", headers=headers)
    assert (await client.post("/api/auth/sign-out", headers=headers)).status_code == 204
    async with page(answer.json()["ticket"], 2001) as viewer:
        assert set(await viewer.next()) == FIELDS
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        assert set(await viewer.next()) == FIELDS


async def test_a_lot_bid_on_from_another_device_is_followed_too(
    copy: FastAPI, client: AsyncClient, db: AsyncSession, people: dict[str, User]
) -> None:
    """A page that shows no lot, such as Settings, still learns of a lot bid on elsewhere, so an
    outbid on it reaches that page (REQ-5 AC5)."""
    auction = await publish(db, people["Theo Lind"], 2001)
    priya = people["Priya Raman"]
    async with page(await ticket_for(client, db, priya)) as viewer:
        assert await messages_for(viewer, 0.3) == []
        await bid(db, auction, priya, 12_000_00)
        await until(viewer, 2001, "leading", seconds=viewers.RECHECK + 1)
        outbid_at = time.monotonic()
        await bid(db, auction, people["Sam Ortiz"], 20_000_00)
        await until(viewer, 2001, "outbid")
        assert time.monotonic() - outbid_at < 1
