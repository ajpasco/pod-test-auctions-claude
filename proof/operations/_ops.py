"""What the operations proofs share: the setup's processes, the load balancer's copies, the steps of
docs/deploy.md as a host runs them, and traffic that bids and loads pages throughout.

The running release is "blue": api1, api2, web1, web2 and worker. The next one is "green": api3,
api4, web3, web4 and worker2, from the images proof/operations/run names in PROOF_NEXT_API_IMAGE,
PROOF_NEXT_WEB_IMAGE and PROOF_NEXT_COMMIT.
"""

import asyncio
import json
import os
import subprocess
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import text
from stage import Account, Lot, Proof, Stack

ROOT = Path(__file__).parents[2]
HERE = Path(__file__).parent
BLUE = {"api": ("api1", "api2"), "web": ("web1", "web2"), "worker": "worker"}
GREEN = {"api": ("api3", "api4"), "web": ("web3", "web4"), "worker": "worker2"}


def expected(name: str) -> dict[str, Any]:
    """The proof's expected results, from proof/operations/expected.json."""
    found: dict[str, Any] = json.loads((HERE / "expected.json").read_text("utf-8"))[
        name
    ]
    return found


def compose(
    *args: str, env: dict[str, str] | None = None, check: bool = True
) -> subprocess.CompletedProcess[str]:
    """Runs `docker compose` on the setup, with both files."""
    done = subprocess.run(
        [
            "docker",
            "compose",
            "--file",
            str(ROOT / "proof" / "compose.yaml"),
            "--file",
            str(HERE / "compose.yaml"),
            "--project-name",
            os.environ["PROOF_PROJECT"],
            *args,
        ],
        env={**os.environ, **(env or {})},
        capture_output=True,
        text=True,
        check=False,
        timeout=900,
    )
    if check and done.returncode:
        raise RuntimeError(
            f"docker compose {' '.join(args)} failed:\n{done.stdout[-3000:]}{done.stderr[-3000:]}"
        )
    return done


def script(*command: str) -> tuple[int, str]:
    """Runs one of the repository's scripts, such as bin/live-check, from its top folder."""
    done = subprocess.run(
        list(command),
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=600,
    )
    return done.returncode, (done.stdout + done.stderr).strip()


def upstreams(*releases: dict[str, Any]) -> str:
    """The load balancer's copies: every API and front end of each release named."""
    lines = []
    for kind, port in (("web", 3000), ("api", 8000)):
        servers = " ".join(
            f"server {name}:{port} resolve;"
            for release in releases
            for name in release[kind]
        )
        lines.append(f"upstream {kind} {{ zone {kind} 64k; {servers} }}")
    return "\n".join(lines) + "\n"


def route(*releases: dict[str, Any]) -> None:
    """Sends traffic to the copies of the releases named, and away from any other: rewrites the
    load balancer's copies and reloads it. Old connections finish on the copies they reached."""
    Path(os.environ["PROOF_LIVE_DIR"], "upstreams.conf").write_text(
        upstreams(*releases), "utf-8"
    )
    compose("exec", "-T", "balancer", "nginx", "-s", "reload")
    # nginx starts its new workers in the background.
    time.sleep(1)


class Clock:
    """Seconds since the proof began, for the timings it publishes."""

    def __init__(self) -> None:
        self.start = time.monotonic()

    def __call__(self) -> float:
        return time.monotonic() - self.start


# The steps of docs/deploy.md


async def deploy(
    proof: Proof,
    clock: Clock,
    before_step_4: Callable[[], Awaitable[None]] | None = None,
) -> dict[str, float]:
    """docs/deploy.md's "Later deploys", steps 1 to 5, from blue to green. `./release merge`'s
    backup is the kit's own and is left out. Returns when each step began, by `clock`."""
    began: dict[str, float] = {}
    began["1"] = clock()
    proof.note(
        f"{began['1']:.1f}s: step 1, the next release is built:"
        f" {os.environ['PROOF_NEXT_API_IMAGE']} and {os.environ['PROOF_NEXT_WEB_IMAGE']}"
        f" ({os.environ['PROOF_NEXT_COMMIT']})."
    )
    began["2"] = clock()
    migrated = await asyncio.to_thread(
        compose, "run", "--rm", "--no-deps", "api3", "alembic", "upgrade", "app@head"
    )
    proof.note(
        f"{began['2']:.1f}s: step 2, `alembic upgrade app@head` from the next release:\n"
        + (migrated.stdout + migrated.stderr).strip()
    )
    began["3"] = clock()
    await asyncio.to_thread(
        compose, "up", "--detach", "--wait", "--no-deps", *GREEN["api"], *GREEN["web"]
    )
    await asyncio.to_thread(route, BLUE, GREEN)
    proof.note(
        f"{began['3']:.1f}s: step 3, the new copies answer /healthz with 200 and take traffic"
        f" from {clock():.1f}s."
    )
    if before_step_4:
        await before_step_4()
    began["4"] = clock()
    await asyncio.to_thread(route, GREEN)
    await asyncio.to_thread(
        compose, "stop", "--timeout", "10", *BLUE["api"], *BLUE["web"]
    )
    await asyncio.to_thread(compose, "stop", "--timeout", "10", BLUE["worker"])
    await asyncio.to_thread(compose, "up", "--detach", "--no-deps", GREEN["worker"])
    proof.note(
        f"{began['4']:.1f}s: step 4, the old copies stopped and the worker restarted on the next"
        f" commit by {clock():.1f}s."
    )
    began["5"] = clock()
    began["done"] = await checked_after(proof, clock, "step 5")
    return began


async def roll_back(proof: Proof, clock: Clock) -> dict[str, float]:
    """docs/deploy.md's "Roll back", steps 1 to 4, from green to blue."""
    began: dict[str, float] = {}
    began["1"] = clock()
    await asyncio.to_thread(
        compose,
        "up",
        "--detach",
        "--wait",
        "--no-deps",
        *BLUE["api"],
        *BLUE["web"],
        BLUE["worker"],
    )
    proof.note(
        f"{began['1']:.1f}s: step 1, the previous build started; /healthz answers 200 by"
        f" {clock():.1f}s."
    )
    began["2"] = clock()
    await asyncio.to_thread(route, BLUE)
    await asyncio.to_thread(
        compose,
        "stop",
        "--timeout",
        "10",
        *GREEN["api"],
        *GREEN["web"],
        GREEN["worker"],
    )
    proof.note(
        f"{began['2']:.1f}s: step 2, traffic sent to it and the bad copies stopped by"
        f" {clock():.1f}s."
    )
    proof.note(f"{clock():.1f}s: step 3, the database is left as it is.")
    began["4"] = clock()
    began["done"] = await checked_after(proof, clock, "step 4")
    return began


async def checked_after(proof: Proof, clock: Clock, step: str) -> float:
    """Runs bin/deployed-commit and bin/live-check, as the step says. Returns when they ended."""
    code, said = await asyncio.to_thread(script, "bin/deployed-commit")
    proof.note(f"{clock():.1f}s: {step}, bin/deployed-commit ({code}): {said}")
    code, said = await asyncio.to_thread(script, "bin/live-check")
    proof.note(f"{clock():.1f}s: {step}, bin/live-check ({code}):\n{said}")
    proof.check(f"{step}: bin/live-check passes", 0, code)
    return clock()


# Traffic


@dataclass
class Sent:
    """One request and its answer. `failed` is a request with no answer or a 5xx."""

    kind: str
    sent: float
    answered: float
    status: int | None
    body: dict[str, Any] = field(default_factory=dict)

    @property
    def failed(self) -> bool:
        if self.kind == "page":
            return self.status != 200
        return self.status is None or self.status >= 500


class Traffic:
    """Bidders who raise their maximum on one lot every few seconds, staying under the limit of
    20 bids a minute, and visitors who load its page and the home page, through the load
    balancer, until stopped."""

    BID_EVERY = 4.0
    PAGE_EVERY = 0.5

    def __init__(
        self, stack: Stack, clock: Clock, lot: Lot, bidders: Sequence[Account]
    ) -> None:
        self.stack, self.clock, self.lot, self.bidders = stack, clock, lot, bidders
        self.sent: list[Sent] = []
        self.raises = 0
        self.stopping = asyncio.Event()
        self.tasks: list[asyncio.Task[None]] = []

    def start(self) -> None:
        gap = self.BID_EVERY / len(self.bidders)
        self.tasks = [
            asyncio.create_task(self._bidder(who, i * gap))
            for i, who in enumerate(self.bidders)
        ]
        self.tasks += [
            asyncio.create_task(self._visitor(path, i * self.PAGE_EVERY / 2))
            for i, path in enumerate((f"/lots/{self.lot.number}", "/"))
        ]

    async def stop(self) -> None:
        self.stopping.set()
        await asyncio.gather(*self.tasks)

    def next_maximum(self) -> int:
        # Each one $100 above every maximum before it, so each is accepted.
        self.raises += 1
        return self.lot_start + self.raises * 100_00

    lot_start = 1_000_00

    async def _bidder(self, who: Account, delay: float) -> None:
        await asyncio.sleep(delay)
        while not self.stopping.is_set():
            sent = self.clock()
            answer = await self.stack.bid(who, self.lot.auction_id, self.next_maximum())
            body: dict[str, Any] = {}
            if answer is not None:
                try:
                    body = answer.json()
                except ValueError:
                    body = {}
            self.sent.append(
                Sent(
                    "bid",
                    sent,
                    self.clock(),
                    answer.status_code if answer else None,
                    body,
                )
            )
            await self._wait(self.BID_EVERY)

    async def _visitor(self, path: str, delay: float) -> None:
        await asyncio.sleep(delay)
        while not self.stopping.is_set():
            sent = self.clock()
            try:
                answer = await self.stack.http.get(
                    f"{self.stack.web}{path}", follow_redirects=True
                )
                status: int | None = answer.status_code
            except httpx.HTTPError:
                status = None
            self.sent.append(Sent("page", sent, self.clock(), status))
            await self._wait(self.PAGE_EVERY)

    async def _wait(self, seconds: float) -> None:
        try:
            await asyncio.wait_for(self.stopping.wait(), seconds)
        except TimeoutError:
            pass

    # What happened

    def bids(self) -> list[Sent]:
        return [s for s in self.sent if s.kind == "bid"]

    def pages(self) -> list[Sent]:
        return [s for s in self.sent if s.kind == "page"]

    def accepted(self) -> list[Sent]:
        return [s for s in self.bids() if s.status == 201]

    def summary(self) -> str:
        bids, pages = self.bids(), self.pages()
        return (
            f"{len(bids)} bids sent: {len(self.accepted())} accepted,"
            f" {sum(s.failed for s in bids)} failed; {len(pages)} pages loaded,"
            f" {sum(s.failed for s in pages)} failed."
        )

    def failures(self, kind: str, since: float = 0.0) -> list[str]:
        """Each failed request of the kind sent from `since` on, with its answer."""
        return [
            f"{s.sent:.1f}s: {s.status} {json.dumps(s.body)[:160]}"
            for s in self.sent
            if s.kind == kind and s.failed and s.sent >= since
        ]


async def receipts(stack: Stack, auction_id: int) -> tuple[set[str], set[str]]:
    """The receipt codes of the auction's bids in its saved log, as **Save log** gives it, and in
    the database."""
    log = await stack.log_file(auction_id)
    logged = {e["code"] for e in log["entries"] if e["kind"] == "bid"}
    async with stack.sessions() as db:
        stored = set(
            await db.scalars(
                text("SELECT receipt_code FROM bids WHERE auction_id = :id"),
                {"id": auction_id},
            )
        )
    return logged, stored


def price_text(cents: int) -> str:
    """A price as the page writes it: $1,234.50, or $129,500 with no cents."""
    dollars = f"${cents / 100:,.2f}"
    return dollars.removesuffix(".00")
