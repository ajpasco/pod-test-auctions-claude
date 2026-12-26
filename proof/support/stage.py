"""What the proof scripts share: the setup in proof/compose.yaml as this computer reaches it, and a
record of each check. A proof script calls `proof(name, body)`; `body` gets a `Proof` and a `Stack`.

Accounts and lots are written straight to the database, as the sample data does, because signing
up needs an invite and an email. Bids, logs and pages go through the apps, as a person's would.
proof/run sets the settings from proof/support/env.sh and runs each script from api/.
"""

import asyncio
import json
import os
import secrets
import subprocess
import sys
import tempfile
import traceback
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, NoReturn
from uuid import uuid4

import httpx
from sqlalchemy import func, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.accounts import csrf
from app.accounts.sessions import hash_token
from app.auctions import scheduling
from app.auctions.clock import db_now, in_ms, sample_time
from app.db.engine import make_engine, make_sessions
from app.db.models import LOT_NUMBERS, Listing, ListingPhoto, Session, User

__all__ = ["Proof", "Stack", "expected", "in_ms", "proof"]

ROOT = Path(__file__).parents[2]
API = ROOT / "api"
# The app's processes. PostgreSQL, the stand-ins and the load balancer stay up, as a host's would.
APP = ("api1", "api2", "worker", "web1", "web2")
# What one run adds to each name and email, as both are unique, so a second run against the same
# setup meets no old account.
RUN = secrets.token_hex(3)


def expected(name: str) -> dict[str, Any]:
    """The proof's expected results, from proof/auctions/expected.json."""
    found: dict[str, Any] = json.loads(
        (ROOT / "proof" / "auctions" / "expected.json").read_text("utf-8")
    )[name]
    return found


def shown(value: object) -> str:
    return json.dumps(value, default=str, ensure_ascii=False)


class Proof:
    """Prints each check as it runs, with Pass or Fail, and what was expected when it fails."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.passed = 0
        self.failed = 0

    def check(self, what: str, expected: object, got: object) -> bool:
        if expected == got:
            self.passed += 1
            print(f"Pass: {what}", flush=True)
            return True
        self.failed += 1
        print(f"Fail: {what}: expected {shown(expected)}, got {shown(got)}", flush=True)
        return False

    def note(self, line: str) -> None:
        print(f"      {line}".replace("\n", "\n      "), flush=True)


# Compared by identity, so an account can key a dict.
@dataclass(eq=False)
class Account:
    user_id: int
    name: str
    email: str
    headers: dict[str, str]


@dataclass
class Lot:
    auction_id: int
    number: int
    title: str
    ends_at: datetime


@dataclass
class Entry:
    sequence: int
    kind: str
    data: dict[str, Any]


class Stack:
    """The running setup, reached from this computer through the ports proof/compose.yaml publishes."""

    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions
        self.api = f"http://{os.environ['API_HOST']}"
        self.web = f"http://{os.environ['APP_HOST']}"
        # The stand-ins' address. A probe of a real host has none (proof/access/on-host).
        self.local = os.environ.get("LOCAL_SERVICES_URL", "")
        # Each API copy on its own, past the load balancer.
        self.api_copies = tuple(
            f"http://127.0.0.1:{os.environ[name]}"
            for name in ("PROOF_API1_PORT", "PROOF_API2_PORT")
        )
        self.http = httpx.AsyncClient(
            timeout=30, limits=httpx.Limits(max_connections=400)
        )

    # Accounts and lots

    async def account(self, name: str) -> Account:
        """A signed-in account with a confirmed email, and the headers its browser would send."""
        token = secrets.token_urlsafe(32)
        email = f"{name.lower().replace(' ', '.')}.{RUN}@example.com"
        async with self.sessions() as db:
            user = User(
                email=email, display_name=f"{name} {RUN}", email_confirmed_at=func.now()
            )
            db.add(user)
            await db.flush()
            db.add(
                Session(
                    token_hash=hash_token(token),
                    user_id=user.id,
                    expires_at=func.now() + timedelta(days=1),
                )
            )
            await db.commit()
            user_id = user.id
        headers = {
            "Origin": f"http://{os.environ['APP_HOST']}",
            "Cookie": f"lotline_session={token}",
            "X-CSRF-Token": csrf.token_for(token),
        }
        return Account(user_id, name, email, headers)

    async def lot(
        self,
        seller: Account,
        title: str,
        ends_in: timedelta,
        starting_price_cents: int = 100_00,
    ) -> Lot:
        """A live one-day auction, published a day before `ends_in` from now, so its log's first
        entry gives the end it really has. The sample data's closed lots are made the same way."""
        async with self.sessions() as db:
            starts_at = await db_now(db) + ends_in - timedelta(days=1)
            listing = Listing(
                seller_id=seller.user_id,
                lot_number=await db.scalar(LOT_NUMBERS.next_value()),
                title=title,
                description="Made by the proof tests in proof/.",
                category="Other",
                location="Portland, OR",
                starting_price_cents=starting_price_cents,
                length_days=1,
                status="published",
                published_at=starts_at,
            )
            db.add(listing)
            await db.flush()
            # Every published listing has a checked photo. The stand-in for R2 holds none, so the
            # page shows an empty frame, which no check here reads.
            keys = [
                f"proof/{listing.id}/{size}.webp"
                for size in ("small", "medium", "large")
            ]
            db.add(
                ListingPhoto(
                    listing_id=listing.id,
                    position=1,
                    upload_key=f"uploads/proof-{listing.id}",
                    small_key=keys[0],
                    medium_key=keys[1],
                    large_key=keys[2],
                    checked_at=starts_at,
                )
            )
            with sample_time(starts_at):
                auction = await scheduling.schedule(db, listing)
            await db.commit()
            assert listing.lot_number is not None
            return Lot(auction.id, listing.lot_number, title, auction.ends_at)

    # Through the apps

    async def bid(
        self, who: Account, auction_id: int, maximum_cents: int, api: str | None = None
    ) -> httpx.Response | None:
        """Sends a bid as the bid form does. None when no answer came."""
        try:
            return await self.http.post(
                f"{api or self.api}/api/auctions/{auction_id}/bids",
                json={"maximum_cents": maximum_cents, "client_token": str(uuid4())},
                headers=who.headers,
            )
        except httpx.HTTPError:
            return None

    @staticmethod
    def refusal(answer: httpx.Response | None) -> list[object] | None:
        """A refusal as [status, code, message]."""
        if answer is None:
            return None
        try:
            body = answer.json()
        except ValueError:
            body = {}
        return [answer.status_code, body.get("code"), body.get("message")]

    async def log_file(self, auction_id: int) -> dict[str, Any]:
        """The saved log, as **Save log** gives it."""
        answer = await self.http.get(f"{self.api}/api/auctions/{auction_id}/log/file")
        answer.raise_for_status()
        log: dict[str, Any] = answer.json()
        return log

    def verify(self, log: dict[str, Any]) -> tuple[int, str]:
        """Runs the separate verifier, `node tools/verifier/verify.mjs`, on a saved log."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "auction-log.json"
            path.write_text(json.dumps(log), "utf-8")
            done = subprocess.run(
                ["node", str(ROOT / "tools" / "verifier" / "verify.mjs"), str(path)],
                capture_output=True,
                check=False,
                text=True,
                timeout=60,
            )
        return done.returncode, (done.stdout + done.stderr).strip()

    def page_check(self, lot: int, title: str) -> dict[str, Any]:
        """What the lot page's **Verify result** and its bid log show, read in Chromium through
        the front ends: `name`, `alert` and `text` of the result, `logAlert` and `marked` entries
        of the log. `error` when the page could not be read."""
        done = subprocess.run(
            [
                "node",
                str(ROOT / "proof" / "support" / "page-check.mjs"),
                self.web,
                str(lot),
                title,
            ],
            capture_output=True,
            check=False,
            text=True,
            timeout=180,
        )
        if done.returncode:
            return {"error": f"{done.stdout}{done.stderr}".strip()}
        shown: dict[str, Any] = json.loads(done.stdout)
        return shown

    def tamper(self, lot: int, *change: str) -> str:
        """Changes the log in the database with the local-only command bin/tamper runs."""
        done = subprocess.run(
            [sys.executable, "-m", "local.tamper", str(lot), *change],
            cwd=API,
            capture_output=True,
            check=False,
            text=True,
            timeout=60,
        )
        if done.returncode:
            raise RuntimeError(f"bin/tamper failed: {done.stdout}{done.stderr}")
        return (
            done.stdout + done.stderr
        ).strip() or f"Changed lot {lot}: {' '.join(change)}."

    def sent_mail(self) -> list[dict[str, Any]]:
        """Every message the Postmark stand-in has been sent."""
        messages: list[dict[str, Any]] = httpx.get(f"{self.local}/sent-mail").json()
        return messages

    def mail_for(self, *people: Account) -> dict[Account, list[dict[str, Any]]]:
        sent = self.sent_mail()
        return {
            who: [m for m in sent if who.email in str(m.get("To", ""))]
            for who in people
        }

    # The database, read directly

    async def now(self) -> datetime:
        async with self.sessions() as db:
            return await db_now(db)

    async def sleep_until(self, when: datetime) -> None:
        """Waits until `when` by the database clock, which decides every time in an auction."""
        # Again after each wait, in case this computer's clock ran a little fast.
        for _ in range(10):
            left = (when - await self.now()).total_seconds()
            if left <= 0:
                return
            await asyncio.sleep(left)

    async def row(self, auction_id: int) -> dict[str, Any]:
        async with self.sessions() as db:
            found = (
                await db.execute(
                    text(
                        "SELECT status, ends_at, closed_at, bid_count, current_price_cents"
                        " FROM auctions WHERE id = :id"
                    ),
                    {"id": auction_id},
                )
            ).one()
        return dict(found._mapping)

    async def entries(self, auction_id: int) -> list[Entry]:
        async with self.sessions() as db:
            found = await db.execute(
                text(
                    "SELECT sequence, kind, data FROM log_entries"
                    " WHERE auction_id = :id ORDER BY sequence"
                ),
                {"id": auction_id},
            )
        return [Entry(*each) for each in found]

    async def orders(self, auction_id: int) -> int:
        async with self.sessions() as db:
            count = await db.scalar(
                text("SELECT count(*) FROM orders WHERE auction_id = :id"),
                {"id": auction_id},
            )
        return int(count or 0)

    async def wait_closed(self, auction_id: int, longest: timedelta) -> str:
        """The auction's status once it is no longer live, or as it is after `longest`."""
        deadline = await self.now() + longest
        while True:
            status = str((await self.row(auction_id))["status"])
            if status not in ("scheduled", "live") or await self.now() > deadline:
                return status
            await asyncio.sleep(0.25)

    # The app's processes

    def compose(self, *args: str) -> None:
        subprocess.run(
            [
                "docker",
                "compose",
                "--file",
                str(ROOT / "proof" / "compose.yaml"),
                "--project-name",
                os.environ["PROOF_PROJECT"],
                *args,
            ],
            check=True,
            capture_output=True,
            timeout=600,
        )

    def stop_app(self) -> None:
        self.compose("stop", "--timeout", "10", *APP)

    def start_app(self) -> None:
        self.compose("start", *APP)


def proof(name: str, body: Callable[[Proof, Stack], Awaitable[None]]) -> NoReturn:
    """Runs one proof and exits 0 when every check passed, 1 when any failed or it stopped."""
    record = Proof(name)

    async def main() -> None:
        engine = make_engine(os.environ["DATABASE_URL"])
        stack = Stack(make_sessions(engine))
        try:
            await body(record, stack)
        finally:
            await stack.http.aclose()
            await engine.dispose()

    try:
        asyncio.run(main())
    except Exception:  # noqa: BLE001 - whatever stops a proof is its failure, and is printed.
        record.check(
            "the proof ran to its end",
            "no error",
            traceback.format_exc(limit=-3, chain=False),
        )
    if not record.passed and not record.failed:
        record.check("the proof made a check", True, False)
    print(f"{name}: {record.passed} passed, {record.failed} failed.", flush=True)
    sys.exit(1 if record.failed else 0)
