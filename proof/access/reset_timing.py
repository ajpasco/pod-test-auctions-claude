"""A reset request's timing, healthy and during three faults (REQ-1 AC4, BUG-76, from BUG-72's QA).

Asking for a reset link must not show whether an email has an account. Rounds alternate, in a
shuffled order, between an email with an account (a fresh one each round, so each is within its
limit) and one without. Each round times:

- the answer to `POST /api/password-resets`;
- the next request, sent as soon as the answer is in;
- the requests sent 1 to 6.6 seconds after the request, when the worker sends a known email's link.
  Their mean, and the slowest.

It does that with the database and queue healthy, and with each fault BUG-72's second round found:
the database reads but cannot write, the queue refuses jobs, and the queue never replies. The
worker runs apart from the API, in its own container with its own share of the processor.

Expected: every answer is the same for both, and for no measure do the two differ by more than
chance (a two-sided Mann-Whitney test, p at least the `least_p` of expected.json). The table of
medians and of how often a known email took longer is printed for the founder. 50,000 finished
jobs are put in the queue's table first, as for BUG-72's QA.

PROOF_RESET_ROUNDS changes the rounds of each kind in each condition, for a longer run on a host.
`proof/access/on-host` runs it against a real host instead (docs/deploy.md, launch checklist): then
PROOF_RESET_API is the API's address, PROOF_RESET_ORIGIN the front end's, and no jobs are added.
"""

import asyncio
import json
import math
import os
import random
import secrets
import statistics
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from stage import RUN, Account, Proof, Stack, proof

HERE = Path(__file__).parent
ASK = "/api/password-resets"


def expected() -> dict[str, Any]:
    found: dict[str, Any] = json.loads((HERE / "expected.json").read_text("utf-8"))[
        "reset_timing"
    ]
    return found


async def psql(stack: Stack, *statements: str) -> None:
    """Runs each statement on its own, outside a transaction, as the app's database user, which
    owns the tables. ALTER SYSTEM also needs a superuser or its grant."""
    engine = stack.sessions.kw["bind"]
    async with engine.connect() as connection:
        alone = await connection.execution_options(isolation_level="AUTOCOMMIT")
        for statement in statements:
            await alone.execute(text(statement))


# The faults. Each is started, the rounds run, and then it is ended.


@asynccontextmanager
async def healthy(stack: Stack) -> AsyncIterator[None]:
    yield


@asynccontextmanager
async def database_cannot_write(stack: Stack) -> AsyncIterator[None]:
    """Every new transaction is read-only, in every open connection too, as on a standby."""
    await psql(
        stack,
        "ALTER SYSTEM SET default_transaction_read_only = on",
        "SELECT pg_reload_conf()",
    )
    await asyncio.sleep(2)
    try:
        yield
    finally:
        await psql(
            stack,
            "ALTER SYSTEM RESET default_transaction_read_only",
            "SELECT pg_reload_conf()",
        )
        await asyncio.sleep(2)


@asynccontextmanager
async def queue_refuses(stack: Stack) -> AsyncIterator[None]:
    """Every job the queue is given is refused with an error."""
    await psql(
        stack,
        "CREATE OR REPLACE FUNCTION proof_refuse_job() RETURNS trigger LANGUAGE plpgsql AS"
        " $$ BEGIN RAISE EXCEPTION 'The proof makes the queue refuse jobs.'; END $$",
        "CREATE TRIGGER proof_refuse_job BEFORE INSERT ON procrastinate_jobs"
        " FOR EACH STATEMENT EXECUTE FUNCTION proof_refuse_job()",
    )
    try:
        yield
    finally:
        await psql(
            stack, "DROP TRIGGER IF EXISTS proof_refuse_job ON procrastinate_jobs"
        )


@asynccontextmanager
async def queue_never_replies(stack: Stack) -> AsyncIterator[None]:
    """The queue's table is locked by another session, so every call to the queue waits."""
    async with stack.sessions() as holder:
        await holder.execute(
            text("LOCK TABLE procrastinate_jobs IN ACCESS EXCLUSIVE MODE")
        )
        try:
            yield
        finally:
            await holder.rollback()
    await asyncio.sleep(2)


FAULTS: dict[str, Callable[[Stack], Any]] = {
    "healthy": healthy,
    "the database reads but cannot write": database_cannot_write,
    "the queue refuses jobs": queue_refuses,
    "the queue never replies": queue_never_replies,
}
# What a test write gives during each, so a fault that did not start cannot pass.
SIGNS = {
    "healthy": "written",
    "the database reads but cannot write": "read-only",
    "the queue refuses jobs": "refused",
    "the queue never replies": "still waiting after 1 second",
}


async def test_write(stack: Stack) -> str:
    """Writes a row of the app's and a job, in a transaction that is then rolled back."""
    async with stack.sessions() as db:
        try:
            await db.execute(text("SET LOCAL lock_timeout = '1s'"))
            await db.execute(
                text("UPDATE users SET display_name = display_name WHERE false")
            )
            await db.execute(
                text(
                    "INSERT INTO procrastinate_jobs (queue_name, task_name, args, status)"
                    " VALUES ('default', 'proof_test_write', '{}', 'succeeded')"
                )
            )
            found = "written"
        except DBAPIError as error:
            said = str(error.orig)
            found = (
                "read-only"
                if "read-only transaction" in said
                else "refused"
                if "refuse jobs" in said
                else "still waiting after 1 second"
                if "lock timeout" in said
                else said
            )
        await db.rollback()
    return found


# Measures


def p_value(a: list[float], b: list[float]) -> float:
    """Two-sided Mann-Whitney U test, by its normal approximation with ties counted half."""
    u = sum((x > y) + 0.5 * (x == y) for x in a for y in b)
    n, m = len(a), len(b)
    mean = n * m / 2
    spread = math.sqrt(n * m * (n + m + 1) / 12)
    z = (abs(u - mean) - 0.5) / spread if spread else 0.0
    return math.erfc(max(z, 0.0) / math.sqrt(2))


def longer(a: list[float], b: list[float]) -> float:
    """How often a value of `a` is above one of `b`; 50% is chance."""
    return sum((x > y) + 0.5 * (x == y) for x in a for y in b) / (len(a) * len(b))


async def timed(call: Awaitable[httpx.Response]) -> tuple[float, httpx.Response | None]:
    start = time.perf_counter()
    try:
        answer = await call
    except httpx.HTTPError:
        answer = None
    return (time.perf_counter() - start) * 1000, answer


async def round_(
    stack: Stack, api: str, email: str, want: dict[str, Any]
) -> dict[str, Any]:
    origin = {"Origin": os.environ.get("PROOF_RESET_ORIGIN") or stack.web}
    async with (
        httpx.AsyncClient(base_url=api, timeout=60) as asking,
        httpx.AsyncClient(base_url=api, timeout=60) as beside,
    ):
        # Open both connections first, so neither round pays for one.
        for _ in range(3):
            await asking.get("/version")
            await beside.get("/version")
            await beside.get("/healthz")
        start = time.perf_counter()
        answer_ms, answer = await timed(
            asking.post(ASK, json={"email": email}, headers=origin)
        )
        next_ms, _ = await timed(asking.get("/version"))
        late: list[float] = []
        await asyncio.sleep(want["late_from_seconds"] - (time.perf_counter() - start))
        paths = ("/version", "/healthz")
        while time.perf_counter() - start < want["late_to_seconds"]:
            took, _ = await timed(beside.get(paths[len(late) % 2]))
            late.append(took)
            await asyncio.sleep(0.002)
    await asyncio.sleep(want["gap_seconds"] - (time.perf_counter() - start))
    return {
        "answer": [answer.status_code, answer.text] if answer is not None else None,
        "answer_ms": answer_ms,
        "next_ms": next_ms,
        "late_mean_ms": statistics.mean(late) if late else math.inf,
        "late_slowest_ms": max(late) if late else math.inf,
    }


MEASURES = {
    "the answer's time": "answer_ms",
    "the next request's time": "next_ms",
    "the mean time 1 to 6 seconds after": "late_mean_ms",
    "the slowest time 1 to 6 seconds after": "late_slowest_ms",
}


async def reset_timing(proof: Proof, stack: Stack) -> None:
    want = expected()
    rounds = int(os.environ.get("PROOF_RESET_ROUNDS") or want["rounds_per_kind"])
    # One API copy, as a person's requests to the same address would mostly reach, or the host's.
    on_host = bool(os.environ.get("PROOF_RESET_API"))
    api = os.environ.get("PROOF_RESET_API") or stack.api_copies[0]
    proof.note(
        f"{rounds} rounds of each kind in each of {len(FAULTS)} conditions, against {api},"
        f" {want['gap_seconds']} seconds apart."
    )
    if not on_host:
        await psql(
            stack,
            "INSERT INTO procrastinate_jobs (queue_name, task_name, args, status, scheduled_at,"
            " attempts, queueing_lock) SELECT 'default', 'send_notification',"
            " jsonb_build_object('notification_id', 9000000 + g), 'succeeded',"
            " now() - interval '1 day', 1, NULL FROM generate_series(1, 50000) g",
            "VACUUM ANALYZE procrastinate_jobs",
        )
    # Every known account is made first: while the database cannot write, nothing can be added.
    known: dict[str, list[Account]] = {
        fault: [await stack.account(f"Reset {i}-{n}") for n in range(rounds)]
        for i, fault in enumerate(FAULTS)
    }
    shuffle = random.Random(RUN)

    for fault, start in FAULTS.items():
        results: dict[str, list[dict[str, Any]]] = {"known": [], "unknown": []}
        order = ["known"] * rounds + ["unknown"] * rounds
        shuffle.shuffle(order)
        accounts = iter(known[fault])
        async with start(stack):
            proof.check(f"{fault}: a test write", SIGNS[fault], await test_write(stack))
            for kind in order:
                email = (
                    next(accounts).email
                    if kind == "known"
                    else f"nobody.{secrets.token_hex(5)}.{RUN}@example.com"
                )
                results[kind].append(await round_(stack, api, email, want))

        answers = {
            kind: sorted({json.dumps(r["answer"]) for r in found})
            for kind, found in results.items()
        }
        proof.note(f"{fault}: answers {json.dumps(answers['known'])[:300]}")
        proof.check(
            f"{fault}: the answer is the same for an email with an account and one without",
            answers["unknown"],
            answers["known"],
        )
        proof.check(f"{fault}: every round got one answer", 1, len(answers["known"]))
        for measure, key in MEASURES.items():
            a = [r[key] for r in results["known"]]
            b = [r[key] for r in results["unknown"]]
            p = p_value(a, b)
            proof.note(
                f"{fault}, {measure}: median {statistics.median(a):.2f} ms with an account,"
                f" {statistics.median(b):.2f} ms without; with an account took longer"
                f" {100 * longer(a, b):.0f}% of the time (50% is chance), p = {p:.4f},"
                f" {len(a)} and {len(b)} rounds"
            )
            proof.check(
                f"{fault}, {measure}: no clear difference (p at least {want['least_p']})",
                True,
                p >= want["least_p"],
            )

    # Procrastinate's worker stops when it cannot write its heartbeat. A host starts it again, as
    # docs/deploy.md asks; the proof setup does not, so the proof does.
    await asyncio.sleep(5)
    health = await stack.http.get(f"{api}/healthz/worker")
    proof.note(f"After the faults, /healthz/worker answers {health.status_code}.")
    if not on_host:
        stack.compose("start", "worker")


if __name__ == "__main__":
    proof("reset_timing", reset_timing)
