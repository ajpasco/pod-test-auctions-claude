"""Last-second rush (REQ-17 AC1, REQ-4 AC1 to AC3 and AC5).

50 accounts send 200 bids, four each, spread over the auction's final second, through the address
the browsers use, which shares them between the two API copies. Expected: exactly one winner, the
bidder with the highest accepted maximum (the earlier on a tie), an extension for each accepted bid
in the last 2 minutes, nothing accepted after the final end, and a log the separate verifier passes.
"""

import asyncio
import random
from datetime import timedelta
from typing import Any

from stage import Proof, Stack, expected, in_ms, proof

EXTENSION_MS = 2 * 60 * 1000


async def rush(proof: Proof, stack: Stack) -> None:
    want = expected("rush")
    seller = await stack.account("Rush Seller")
    bidders = [
        await stack.account(f"Rush Bidder {n}") for n in range(1, want["accounts"] + 1)
    ]
    lot = await stack.lot(seller, "Rush proof lot", ends_in=timedelta(seconds=30))
    proof.note(
        f"Lot {lot.number} ends at {lot.ends_at.isoformat()} by the database clock."
    )

    # Four bids an account, in a shuffled order, with distinct maximums from $100 to $5,000. They
    # rise as the price does, shuffled within each ten, so most are valid and some arrive below
    # the price and are refused.
    chooser = random.Random(53)
    each = want["bids"] // len(bidders)
    maximums = sorted(chooser.sample(range(100_00, 5_000_00, 25), want["bids"]))
    for start in range(0, len(maximums), 10):
        tens = maximums[start : start + 10]
        chooser.shuffle(tens)
        maximums[start : start + 10] = tens
    plan = [bidders[n // each] for n in range(want["bids"])]
    chooser.shuffle(plan)

    window = timedelta(milliseconds=want["window_ms"])
    first = lot.ends_at - window
    await stack.sleep_until(first)
    # The database clock as the first bid goes, and this computer's clock from then on.
    started = await stack.now()
    clock = asyncio.get_running_loop().time
    zero = clock()
    # Spread over what is left of the final second, with a little to spare, as the wait for its
    # start can run a few milliseconds over.
    gap = (lot.ends_at - started).total_seconds() * 0.95 / len(plan)
    sent_at: dict[int, timedelta] = {}

    async def send(n: int) -> tuple[int, Any]:
        await asyncio.sleep(n * gap)
        sent_at[n] = timedelta(seconds=clock() - zero)
        return n, await stack.bid(plan[n], lot.auction_id, maximums[n])

    answers = dict(await asyncio.gather(*(send(n) for n in range(len(plan)))))
    last_sent = started + max(sent_at.values())
    answered = await stack.now()
    proof.note(
        f"The first bid was sent at {started.isoformat()} and the last at"
        f" {last_sent.isoformat()}. Every answer was in by {answered.isoformat()}."
    )
    proof.check(
        "every bid was sent within the final second",
        True,
        first <= started and last_sent < lot.ends_at,
    )

    accepted = {
        n: a for n, a in answers.items() if a is not None and a.status_code == 201
    }
    refused = {
        n: a for n, a in answers.items() if a is not None and 400 <= a.status_code < 500
    }
    unanswered = len(plan) - len(accepted) - len(refused)
    proof.note(f"Accepted: {len(accepted)}. Refused: {len(refused)}.")
    reasons: dict[str, int] = {}
    for answer in refused.values():
        code = str(answer.json().get("code"))
        reasons[code] = reasons.get(code, 0) + 1
    proof.note(f"Refusals by code: {dict(sorted(reasons.items()))}.")
    proof.check("bids with no answer or a server error", want["unanswered"], unanswered)
    proof.check("at least one bid was accepted", True, bool(accepted))

    status = await stack.wait_closed(lot.auction_id, timedelta(minutes=4))
    proof.check("the auction's status after the close", "sold", status)

    # Bids after the close are refused and add nothing.
    before = await stack.entries(lot.auction_id)
    late = [await stack.bid(bidders[n], lot.auction_id, 9_000_00 + n) for n in range(5)]
    for n, answer in enumerate(late, 1):
        proof.check(
            f"late bid {n} after the close",
            want["late_refusal"],
            stack.refusal(answer),
        )
    proof.check(
        "log entries added by the late bids",
        0,
        len(await stack.entries(lot.auction_id)) - len(before),
    )

    entries = before
    bids = {e.data["bid"]: e for e in entries if e.kind == "bid"}
    receipts = {a.json()["bid_number"]: (n, a.json()) for n, a in accepted.items()}
    proof.check(
        "the log's bids are exactly the accepted ones",
        sorted(receipts),
        sorted(bids),
    )

    # The winner: the highest accepted maximum, the earlier bid on a tie (REQ-4 AC5).
    top = max(receipts, key=lambda b: (receipts[b][1]["maximum_cents"], -b))
    winner = bids[top].data["bidder"] if top in bids else None
    closes = [e for e in entries if e.kind == "closed"]
    proof.check("closed entries in the log", want["closes"], len(closes))
    proof.check("orders for the auction", 1, await stack.orders(lot.auction_id))
    if closes:
        proof.check(
            f"the winner is the bidder of bid {top}, the highest maximum",
            winner,
            closes[0].data["winner"],
        )

    # Each accepted bid in the last 2 minutes moves the end to 2 minutes after it (REQ-4 AC1).
    (opened,) = [e for e in entries if e.kind == "opened"]
    end = opened.data["ends"]
    wanted = []
    for entry in sorted(bids.values(), key=lambda e: e.sequence):
        proof.check(
            f"bid {entry.data['bid']} was accepted before the end as it stood",
            True,
            entry.data["time"] < end,
        )
        if entry.data["time"] + EXTENSION_MS > end:
            end = entry.data["time"] + EXTENSION_MS
            wanted.append({"bid": entry.data["bid"], "ends": end})
    got = [e.data for e in entries if e.kind == "extended"]
    proof.check("the extensions in the log", wanted, got)
    row = await stack.row(lot.auction_id)
    proof.check("the auction's final end", end, in_ms(row["ends_at"]))
    if closes:
        proof.check(
            "the close came at or after the final end",
            True,
            closes[0].data["time"] >= end,
        )
        proof.note(f"Closed {closes[0].data['time'] - end} ms after the final end.")

    exit_code, output = stack.verify(await stack.log_file(lot.auction_id))
    proof.note("The separate verifier says:\n" + output)
    proof.check("the separate verifier's exit code", want["verifier_exit"], exit_code)


if __name__ == "__main__":
    proof("rush", rush)
