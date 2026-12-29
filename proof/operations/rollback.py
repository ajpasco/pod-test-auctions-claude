"""Roll back a broken release (REQ-17 AC10, REQ-16 AC8).

Bidders raise their maximums on one lot every few seconds, and visitors load its page, through the
load balancer, from before the deploy to after the rollback. The broken release
(proof/operations/releases/) goes out by docs/deploy.md's "Later deploys": its migration adds a
column, and its health checks pass, but every bid it is sent fails. As soon as a bid fails on it,
it is rolled back by docs/deploy.md's "Roll back", which leaves the database as it is.

Expected: working again, a bid accepted, within 10 minutes of the broken release taking traffic;
every accepted bid is in the saved log, which verifies; and the release before runs on the newer
schema: the column is there, and its bids and pages work.
"""

import asyncio
from datetime import timedelta

from _ops import Clock, Traffic, deploy, expected, receipts, roll_back
from sqlalchemy import text
from stage import Proof, Stack, proof

COLUMN = ("listings", "proof_release_note")


async def has_column(stack: Stack) -> bool:
    async with stack.sessions() as db:
        found = await db.scalar(
            text(
                "SELECT count(*) FROM information_schema.columns"
                " WHERE table_name = :table AND column_name = :column"
            ),
            {"table": COLUMN[0], "column": COLUMN[1]},
        )
    return bool(found)


async def rollback(proof: Proof, stack: Stack) -> None:
    want = expected("rollback")
    clock = Clock()
    seller = await stack.account("Rollback Seller")
    bidders = [await stack.account(f"Rollback Bidder {n}") for n in range(1, 7)]
    lot = await stack.lot(seller, "Rollback proof lot", timedelta(hours=2))
    proof.check("the column is not there before", False, await has_column(stack))

    traffic = Traffic(stack, clock, lot, bidders)
    traffic.start()
    await asyncio.sleep(want["warm_up_seconds"])
    proof.note(f"{clock():.1f}s: before the deploy, {traffic.summary()}")

    deployed = await deploy(proof, clock)
    proof.check(
        "the broken release's migration added its column", True, await has_column(stack)
    )

    # The bad release has all the traffic now. Wait for a bid to fail on it.
    broken_at = None
    for _ in range(int(want["notice_seconds"] / 0.5)):
        failed = [s for s in traffic.bids() if s.failed and s.sent >= deployed["3"]]
        if failed:
            broken_at = min(s.answered for s in failed)
            break
        await asyncio.sleep(0.5)
    proof.check("a bid fails on the broken release", True, broken_at is not None)
    if broken_at is None:
        await traffic.stop()
        return
    proof.note(f"{broken_at:.1f}s: a bid failed on the broken release. Rolling back.")

    rolled = await roll_back(proof, clock)
    # Working again: a bid sent after the rollback began is accepted.
    working_at = None
    for _ in range(120):
        ok = [s for s in traffic.accepted() if s.sent >= rolled["1"]]
        if ok:
            working_at = min(s.answered for s in ok)
            break
        await asyncio.sleep(0.5)
    await asyncio.sleep(want["after_seconds"])
    await traffic.stop()
    proof.note(f"{clock():.1f}s: the traffic stopped. {traffic.summary()}")

    if working_at is not None:
        proof.note(
            f"Working again {working_at - broken_at:.1f} seconds after the first failed bid on"
            f" the broken release, and {working_at - deployed['3']:.1f} seconds after it took"
            " traffic."
        )
    proof.check(
        f"working again within {want['working_again_seconds']} seconds of the broken release"
        " taking traffic",
        True,
        working_at is not None
        and working_at - deployed["3"] <= want["working_again_seconds"],
    )
    for line in traffic.failures("bid")[:10]:
        proof.note(f"A failed bid: {line}")

    # No accepted bid is lost.
    accepted = {s.body["receipt_code"] for s in traffic.accepted()}
    logged, stored = await receipts(stack, lot.auction_id)
    proof.note(
        f"{len(accepted)} bids accepted; {len(logged)} in the saved log, {len(stored)} stored."
    )
    proof.check(
        "accepted bids missing from the saved log", [], sorted(accepted - logged)
    )
    proof.check(
        "accepted bids missing from the database", [], sorted(accepted - stored)
    )
    proof.check(
        "bids in the log that no answer accepted", [], sorted(logged - accepted)
    )
    code, said = stack.verify(await stack.log_file(lot.auction_id))
    proof.note(f"The separate verifier:\n{said}")
    proof.check("the separate verifier's exit code", 0, code)

    # The release before runs on the newer schema.
    after = rolled["done"]
    proof.check(
        "the column is still there after the rollback", True, await has_column(stack)
    )
    proof.check(
        "bids accepted by the release before, on the newer schema",
        True,
        any(s.sent >= after for s in traffic.accepted()),
    )
    proof.check(
        "bids failed after the rollback",
        [],
        traffic.failures("bid", since=after),
    )
    proof.check(
        "pages failed after the rollback",
        [],
        traffic.failures("page", since=after),
    )


if __name__ == "__main__":
    proof("rollback", rollback)
