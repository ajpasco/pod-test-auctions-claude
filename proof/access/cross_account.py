"""Cross-account probes (REQ-17 AC6, REQ-16 AC1, D-19 b).

One account, the victim, has a draft with a resized photo and an upload not yet checked, a live
listing, a sold and paid order with a rating, a bid on another's lot, a watch and its own email
settings. Then another account, a visitor and a suspended account call every endpoint of
`api/openapi.json` with the victim's IDs, as `_probes.py` lists them, straight to the API with a
valid session and CSRF token.

Expected: everything of the victim's that is not public is refused, every admin endpoint is
refused, public listings stay readable, no answer to them holds the victim's private values (the
resized copies' addresses included), and the victim's data is the same afterwards. An endpoint of
`api/openapi.json` with no probe fails the run and is named.

The live connection, `/ws`, is probed the same way (`SOCKETS` in `_probes.py`): each caller follows
the victim's live lot and the friend's lot the victim bid on, with its own ticket when it can get
one. No message it is sent may say where anyone stands or hold the victim's private values. The
victim's own connection, followed first, is told they lead, so the probe is shown to reach it. A
WebSocket route of the app with no entry there fails the run and is named.
"""

import asyncio
import json
import secrets
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
from _probes import PROBES, SOCKETS, Probe, endpoints, missing
from sqlalchemy import func, text
from stage import ROOT, RUN, Account, Proof, Stack, proof
from starlette.routing import WebSocketRoute
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from app.accounts import csrf
from app.accounts.sessions import hash_token
from app.db.models import ListingPhoto, Session
from app.listings.photos import _copy_keys

HERE = Path(__file__).parent
OPENAPI = ROOT / "api" / "openapi.json"
# A bid maximum no other value here has, so finding it in an answer means the maximum leaked.
VICTIM_MAXIMUM = 4_321_17


def expected() -> dict[str, Any]:
    found: dict[str, Any] = json.loads((HERE / "expected.json").read_text("utf-8"))[
        "cross_account"
    ]
    return found


@dataclass
class Caller:
    name: str
    account: Account | None


@dataclass
class Victim:
    account: Account
    things: dict[str, str]
    # Values only the victim may be given, by what they are.
    secrets: dict[str, str]
    # The victim's own reads, compared before and after the probes.
    views: list[str]


async def fresh_headers(stack: Stack, account: Account | None) -> dict[str, str]:
    """A new session for the account, so a probe that signs out leaves the next one signed in.
    A visitor sends only the Origin a browser would."""
    headers = {"Origin": stack.web}
    if account is None:
        return headers
    token = secrets.token_urlsafe(32)
    async with stack.sessions() as db:
        db.add(
            Session(
                token_hash=hash_token(token),
                user_id=account.user_id,
                expires_at=func.now() + timedelta(days=1),
            )
        )
        await db.commit()
    return {
        **headers,
        "Cookie": f"lotline_session={token}",
        "X-CSRF-Token": csrf.token_for(token),
    }


async def sql(stack: Stack, query: str, **values: object) -> list[dict[str, Any]]:
    async with stack.sessions() as db:
        found = await db.execute(text(query), values)
        rows = [dict(row._mapping) for row in found] if found.returns_rows else []
        await db.commit()
    return rows


async def one(stack: Stack, query: str, **values: object) -> Any:
    rows = await sql(stack, query, **values)
    return next(iter(rows[0].values())) if rows else None


async def victim_with_everything(proof: Proof, stack: Stack) -> Victim:
    victim = await stack.account("Probe Victim")
    friend = await stack.account("Probe Friend")
    me = victim.headers

    # A sold lot first, as it takes over 2 minutes to close: a bid in its last 2 would extend it.
    sold = await stack.lot(victim, "Probe sold lot", ends_in=timedelta(seconds=125))
    answer = await stack.bid(friend, sold.auction_id, 100_00)
    proof.check(
        "the friend's bid on the sold lot", 201, answer.status_code if answer else None
    )
    # A live listing.
    live = await stack.lot(victim, "Probe live lot", ends_in=timedelta(hours=1))
    live_id = await one(
        stack, "SELECT listing_id FROM auctions WHERE id = :id", id=live.auction_id
    )
    live_photo = await one(
        stack, "SELECT id FROM listing_photos WHERE listing_id = :id", id=live_id
    )
    # A draft with a private title, a resized photo and an upload not yet checked.
    answer = await stack.http.post(f"{stack.api}/api/listing-drafts", headers=me)
    proof.check("the victim starts a draft", 200, answer.status_code)
    draft_id = answer.json()["id"]
    title = f"Private draft {RUN}-{secrets.token_hex(4)}"
    description = f"Not yet public {secrets.token_hex(8)}"
    answer = await stack.http.put(
        f"{stack.api}/api/listing-drafts/{draft_id}",
        json={
            "title": title,
            "description": description,
            "category": "Other",
            "location": "Portland, OR",
            "starting_price_cents": 50_00,
            "length_days": 7,
            "starts_at": None,
        },
        headers=me,
    )
    proof.check("the victim saves the draft", 200, answer.status_code)
    resized_upload = f"uploads/{secrets.token_urlsafe(24)}"
    small, medium, large = _copy_keys(resized_upload)
    unchecked_upload = f"uploads/{secrets.token_urlsafe(24)}"
    async with stack.sessions() as db:
        resized = ListingPhoto(
            listing_id=draft_id,
            position=1,
            upload_key=resized_upload,
            small_key=small,
            medium_key=medium,
            large_key=large,
            checked_at=func.now(),
        )
        unchecked = ListingPhoto(
            listing_id=draft_id, position=2, upload_key=unchecked_upload
        )
        db.add_all([resized, unchecked])
        await db.commit()
        draft_photo, upload_photo = resized.id, unchecked.id

    proof.check(
        "the sold lot closes",
        "sold",
        await stack.wait_closed(sold.auction_id, timedelta(minutes=4)),
    )
    order_id = None
    for _ in range(120):
        order_id = await one(
            stack, "SELECT id FROM orders WHERE auction_id = :id", id=sold.auction_id
        )
        if order_id:
            break
        await stack.sleep_until(await stack.now() + timedelta(milliseconds=250))
    if order_id is None:
        raise RuntimeError("The sold lot has no order.")
    await sql(
        stack,
        "UPDATE orders SET status = 'paid', paid_at = now() WHERE id = :id",
        id=order_id,
    )
    answer = await stack.http.post(
        f"{stack.api}/api/orders/{order_id}/rating",
        json={"stars": 5, "comment": "Rated by the probe's friend."},
        headers=friend.headers,
    )
    proof.check("the friend rates the victim", 201, answer.status_code)
    rating_id = await one(
        stack, "SELECT id FROM ratings WHERE order_id = :id", id=order_id
    )

    # A bid on the friend's lot, with a maximum no one else may see, and a watch on it.
    theirs = await stack.lot(friend, "Probe friend's lot", ends_in=timedelta(hours=1))
    answer = await stack.bid(victim, theirs.auction_id, VICTIM_MAXIMUM)
    proof.check("the victim's bid", 201, answer.status_code if answer else None)
    receipt = answer.json()["receipt_code"] if answer is not None else "missing"
    answer = await stack.http.put(
        f"{stack.api}/api/auctions/{theirs.auction_id}/watch", headers=me
    )
    proof.check("the victim watches the friend's lot", 204, answer.status_code)
    answer = await stack.http.put(
        f"{stack.api}/api/email-settings",
        json={
            "outbid": False,
            "ending_soon": True,
            "lost": False,
            "unsold": True,
            "payment_received": False,
            "order_unpaid": True,
        },
        headers=me,
    )
    proof.check("the victim saves their email settings", 200, answer.status_code)

    dollars = f"{VICTIM_MAXIMUM // 100:,}.{VICTIM_MAXIMUM % 100:02}"
    return Victim(
        account=victim,
        things={
            "account": str(victim.user_id),
            "draft": str(draft_id),
            "draft_photo": str(draft_photo),
            "upload_photo": str(upload_photo),
            "live": str(live_id),
            "live_photo": str(live_photo),
            "live_auction": str(live.auction_id),
            "live_lot": str(live.number),
            "theirs_auction": str(theirs.auction_id),
            "theirs_lot": str(theirs.number),
            "order": str(order_id),
            "rating": str(rating_id),
            "receipt": receipt,
        },
        secrets={
            "the victim's email": victim.email,
            "the draft's title": title,
            "the draft's description": description,
            "the resized copies' folder": small.rsplit("/", 1)[0],
            "the small copy's address": small,
            "the medium copy's address": medium,
            "the large copy's address": large,
            "the resized photo's upload": resized_upload,
            "the unchecked upload": unchecked_upload,
            "the victim's maximum in cents": str(VICTIM_MAXIMUM),
            "the victim's maximum in dollars": dollars,
        },
        views=[
            "/api/me",
            "/api/email-settings",
            f"/api/listing-drafts/{draft_id}",
            f"/api/listings/{draft_id}/photos",
            f"/api/listings/{live_id}",
            f"/api/listings/{live_id}/photos",
            f"/api/orders/{order_id}",
            "/api/my-listings",
            "/api/my-bids",
            "/api/watches",
            "/api/receipts",
            f"/api/profiles/{victim.user_id}",
        ],
    )


def steady(body: str) -> object:
    """An answer without the server's clock, which some answers carry as `now`."""
    try:
        found = json.loads(body)
    except ValueError:
        return body

    def without_now(value: object) -> object:
        if isinstance(value, dict):
            return {k: without_now(v) for k, v in value.items() if k != "now"}
        if isinstance(value, list):
            return [without_now(each) for each in value]
        return value

    return without_now(found)


async def snapshot(stack: Stack, victim: Victim) -> dict[str, Any]:
    """The victim's data, as they read it and as the database holds it."""
    seen: dict[str, Any] = {}
    for path in victim.views:
        answer = await stack.http.get(
            f"{stack.api}{path}", headers=victim.account.headers
        )
        seen[path] = [answer.status_code, steady(answer.text)]
    me = victim.account.user_id
    tables = {
        "users": "SELECT to_jsonb(u) - 'created_at' AS row FROM users u WHERE id = :me",
        "sessions": "SELECT count(*) AS row FROM sessions WHERE user_id = :me",
        "listings": "SELECT to_jsonb(l) - 'search_vector' AS row FROM listings l"
        " WHERE seller_id = :me ORDER BY id",
        "listing_photos": "SELECT to_jsonb(p) AS row FROM listing_photos p"
        " JOIN listings l ON l.id = p.listing_id WHERE l.seller_id = :me ORDER BY p.id",
        "auctions": "SELECT to_jsonb(a) AS row FROM auctions a"
        " JOIN listings l ON l.id = a.listing_id WHERE l.seller_id = :me ORDER BY a.id",
        "orders": "SELECT to_jsonb(o) AS row FROM orders o"
        " WHERE :me IN (buyer_id, seller_id) ORDER BY id",
        "ratings": "SELECT to_jsonb(r) AS row FROM ratings r"
        " WHERE :me IN (rater_id, rated_id) ORDER BY id",
        "watches": "SELECT to_jsonb(w) AS row FROM watches w WHERE user_id = :me",
        "bids": "SELECT count(*) AS row FROM log_entries e JOIN auctions a"
        " ON a.id = e.auction_id JOIN listings l ON l.id = a.listing_id"
        " WHERE l.seller_id = :me",
        "own bids": "SELECT to_jsonb(b) AS row FROM bids b JOIN auction_bidders n"
        " ON n.auction_id = b.auction_id AND n.bidder_number = b.bidder_number"
        " WHERE n.user_id = :me ORDER BY b.id",
    }
    for name, query in tables.items():
        seen[name] = json.dumps(
            [row["row"] for row in await sql(stack, query, me=me)], default=str
        )
    return seen


def filled(value: Any, values: dict[str, str]) -> Any:
    if isinstance(value, str):
        return value.format(**values)
    if isinstance(value, dict):
        return {key: filled(each, values) for key, each in value.items()}
    return value


async def call(
    stack: Stack,
    name: str,
    probe: Probe,
    target: dict[str, str],
    victim: Victim,
    headers: dict[str, str],
) -> tuple[int | None, str]:
    method, path = name.split(" ", 1)
    for param, thing in target.items():
        path = path.replace(f"{{{param}}}", victim.things[thing])
    values = {
        "victim_email": victim.account.email,
        "draft_title": victim.secrets["the draft's title"],
        "token": str(uuid4()),
    }
    try:
        answer = await stack.http.request(
            method,
            f"{stack.api}{path}",
            params=filled(probe.query, values),
            json=filled(probe.body, values) if probe.body is not None else None,
            headers=headers,
        )
    except httpx.HTTPError as error:
        return None, repr(error)
    return answer.status_code, answer.text


def leaks(victim: Victim, text_: str) -> list[str]:
    return [what for what, value in victim.secrets.items() if value and value in text_]


async def follow(
    stack: Stack, path: str, lots: list[int], headers: dict[str, str]
) -> tuple[list[str], str]:
    """Opens the live connection as a page of the app would, follows `lots` with a ticket made for
    `headers`' session when it gets one, and returns the messages sent within a few seconds of the
    first, with how the ticket went."""
    ticket = None
    made = "no account"
    if "Cookie" in headers:
        answer = await stack.http.post(f"{stack.api}/api/live-tickets", headers=headers)
        made = f"ticket answered {answer.status_code}"
        if answer.status_code == 201:
            ticket = answer.json()["ticket"]
    messages: list[str] = []
    address = stack.api.replace("http", "ws", 1) + path
    try:
        async with connect(
            address, additional_headers={"Origin": stack.web}, open_timeout=10
        ) as socket:
            await socket.send(json.dumps({"lots": lots, "ticket": ticket}))
            while True:
                waited = 10 if len(messages) < len(lots) else 2
                try:
                    message = await asyncio.wait_for(socket.recv(), waited)
                except TimeoutError:
                    break
                messages.append(str(message))
    except (WebSocketException, OSError) as error:
        messages.append(repr(error))
    return messages, made


def socket_routes(routes: list[Any], prefix: str = "") -> list[str]:
    """The path of every WebSocket route, inside included routers too."""
    found = []
    for route in routes:
        router = getattr(route, "original_router", None)
        if router is not None:
            found += socket_routes(router.routes, prefix + router.prefix)
        elif isinstance(route, WebSocketRoute):
            found.append(prefix + route.path)
    return found


async def live_connections(
    proof: Proof, stack: Stack, victim: Victim, callers: list[Caller]
) -> None:
    from app.main import app

    routes = sorted(socket_routes(app.routes))
    proof.note(f"The app's live connections: {routes}")
    proof.check(
        "live connections of the app with no probe",
        [],
        [path for path in routes if path not in SOCKETS],
    )
    proof.check(
        "probes of live connections the app no longer has",
        [],
        [path for path in SOCKETS if path not in routes],
    )
    for path, things in SOCKETS.items():
        lots = [int(victim.things[thing]) for thing in things]
        shown = f"{path} following " + ", ".join(
            f"{victim.things[thing]} ({thing})" for thing in things
        )

        def standings(messages: list[str]) -> dict[int, str | None]:
            found: dict[int, str | None] = {}
            for message in messages:
                try:
                    lot = json.loads(message)
                except ValueError:
                    continue
                if isinstance(lot, dict) and "lot_number" in lot:
                    found[lot["lot_number"]] = lot.get("standing")
            return found

        messages, made = await follow(stack, path, lots, victim.account.headers)
        proof.note(f"{shown} as the victim: {made}, {len(messages)} messages")
        proof.check(
            f"{shown} as the victim: where the victim stands on each",
            {
                lot: "leading" if thing == "theirs_lot" else None
                for lot, thing in zip(lots, things, strict=True)
            },
            standings(messages),
        )
        for caller in callers:
            messages, made = await follow(
                stack, path, lots, await fresh_headers(stack, caller.account)
            )
            what = f"{shown} as {caller.name}"
            proof.note(f"{what}: {made}, {len(messages)} messages")
            proof.check(
                f"{what}: every lot's public state and no one's standing",
                dict.fromkeys(lots),
                standings(messages),
            )
            proof.check(
                f"{what}: the victim's private values in the messages",
                [],
                leaks(victim, "\n".join(messages)),
            )


async def cross_account(proof: Proof, stack: Stack) -> None:
    want = expected()
    refused = set(want["refused"])

    # The probes are the endpoints of api/openapi.json, and that file is the running code's.
    openapi = json.loads(OPENAPI.read_text("utf-8"))
    no_probe, stale = missing(openapi)
    proof.check("endpoints in api/openapi.json with no probe", [], no_probe)
    proof.check("probes of endpoints api/openapi.json no longer has", [], stale)
    from app.main import app

    proof.check(
        "api/openapi.json has every endpoint of the code under test",
        sorted(endpoints(app.openapi())),
        sorted(endpoints(openapi)),
    )

    victim = await victim_with_everything(proof, stack)
    other = await stack.account("Probe Other")
    suspended = await stack.account("Probe Suspended")
    admin = await stack.account("Probe Admin")
    await sql(
        stack,
        "UPDATE users SET suspended_at = now() WHERE id = :id",
        id=suspended.user_id,
    )
    await sql(
        stack, "UPDATE users SET is_admin = true WHERE id = :id", id=admin.user_id
    )
    callers = [
        Caller("another account", other),
        Caller("a visitor", None),
        Caller("a suspended account", suspended),
    ]
    before = await snapshot(stack, victim)

    for name, probe in PROBES.items():
        if name not in endpoints(openapi):
            continue
        method = name.split(" ", 1)[0]
        for target in probe.targets:
            shown = name + "".join(
                f" {param}={victim.things[thing]} ({thing})"
                for param, thing in target.items()
            )
            # Each read is first made by whoever may make it, so a refusal is not a broken probe. It
            # reaches the thing: not refused, and no server error. A draft with an upload not yet
            # checked is answered 422 by preview, which is the owner's own answer.
            if (
                method == "GET"
                and probe.kind in ("owner", "admin")
                and target not in probe.other_kind
            ):
                rightful = (
                    victim.account.headers
                    if probe.kind == "owner"
                    else await fresh_headers(stack, admin)
                )
                status, _ = await call(stack, name, probe, target, victim, rightful)
                proof.check(
                    f"{shown} as its {probe.kind}",
                    "reached",
                    "reached"
                    if status is not None and status not in refused and status < 500
                    else status,
                )
            for caller in callers:
                if probe.kind == "everyone" and caller.account is other:
                    proof.note(
                        f"{shown} as {caller.name}: not sent; {probe.why or 'allowed'}"
                    )
                    continue
                headers = await fresh_headers(stack, caller.account)
                status, body = await call(stack, name, probe, target, victim, headers)
                what = f"{shown} as {caller.name}"
                if probe.kind in ("owner", "admin") or (
                    probe.kind == "everyone" and caller.account is not other
                ):
                    proof.check(
                        what, "refused", "refused" if status in refused else status
                    )
                elif probe.kind == "public":
                    proof.check(
                        what, "readable", "readable" if status == 200 else status
                    )
                elif probe.kind == "own" and caller.account is None:
                    proof.check(
                        what, "refused", "refused" if status in refused else status
                    )
                else:
                    proof.check(
                        what,
                        "answered",
                        "answered" if status is not None and status < 500 else status,
                    )
                proof.check(
                    f"{what}: the victim's private values in the answer",
                    [],
                    leaks(victim, body),
                )

    # The pages a person opens, through the front ends, searched the same way.
    pages = [
        "/",
        f"/lots/{victim.things['live_lot']}",
        f"/lots/{victim.things['theirs_lot']}",
        f"/profiles/{victim.things['account']}",
        f"/orders/{victim.things['order']}",
        f"/my-listings/{victim.things['draft']}/edit",
        f"/my-listings/{victim.things['live']}/edit",
        f"/lots?search={victim.secrets["the draft's title"]}",
    ]
    for page in pages:
        for caller in callers:
            headers = await fresh_headers(stack, caller.account)
            try:
                answer = await stack.http.get(f"{stack.web}{page}", headers=headers)
                status, body = answer.status_code, answer.text
            except httpx.HTTPError as error:
                status, body = None, repr(error)
            what = f"the page {page} as {caller.name}"
            proof.check(
                f"{what} is answered", True, status is not None and status < 500
            )
            proof.check(
                f"{what}: the victim's private values in it", [], leaks(victim, body)
            )

    await live_connections(proof, stack, victim, callers)

    # The resized copies open by their exact address only (REQ-2 AC4); the victim is given it.
    seen = await stack.http.get(
        f"{stack.api}/api/listings/{victim.things['draft']}/photos",
        headers=victim.account.headers,
    )
    proof.check(
        "the victim is given their draft's resized copies' addresses",
        True,
        victim.secrets["the small copy's address"] in seen.text,
    )

    after = await snapshot(stack, victim)
    for part in before:
        proof.check(f"the victim's {part} are unchanged", before[part], after[part])


if __name__ == "__main__":
    proof("cross_account", cross_account)
