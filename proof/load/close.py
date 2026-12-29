"""Load at the close (REQ-17 AC7, REQ-16 AC4 and AC5, REQ-4 AC1 and AC4, REQ-5 AC1 to AC3).

k6 (load/close.js) holds 1,000 watchers on one auction's live connection, through the load
balancer, then sends 50 bids a second for the 60 seconds before the auction's end time as it stands
when the load starts: 3,000 bids, from 200 accounts, 15 each, under the limit of 20 a minute. Each
accepted bid extends the end as REQ-4 says. After the 60 seconds no more bids go, and the auction
closes 2 minutes after the last accepted one (D-19 a). Ten watchers drop in the rush and reconnect.

Expected: no accepted bid lost (each is in the log once, and the log verifies), every update at
every watcher that stayed within 1 second, 95% of accepted bids answered within 500 ms, refusals
counted apart with their times reported but not held to the target, the end moved by each accepted
bid, the close 2 minutes after the last accepted one, and every watcher, the dropped ones too,
ending with the final price.
"""

from collections import Counter
from datetime import timedelta
from typing import Any

from _load import (
    INSIDE,
    expected,
    k6,
    machine,
    rising_maximums,
    stats,
    update_delays,
    within,
)
from stage import Proof, Stack, in_ms, proof


async def close(proof: Proof, stack: Stack) -> None:
    want = expected("close")
    proof.note(machine())
    count = want["bids_per_second"] * want["seconds"]
    window_ms = want["seconds"] * 1000
    seller = await stack.account("Load Seller")
    bidders = [
        await stack.account(f"Load Bidder {n}") for n in range(1, want["accounts"] + 1)
    ]
    lot = await stack.lot(
        seller, "Load proof lot", ends_in=timedelta(seconds=want["lead_seconds"])
    )
    end_ms = in_ms(lot.ends_at)
    start_ms = end_ms - window_ms
    proof.note(
        f"Lot {lot.number} ends at {lot.ends_at.isoformat()} by the database clock, so the"
        f" bids go in the {want['seconds']} seconds before it."
    )

    # Bid n comes from account n mod 200, so each sends one every 4 seconds. Each maximum is one
    # increment above the one before, so a bid that overtakes another in flight is refused.
    maximums = rising_maximums(count, 100_00)
    plan = [
        {"headers": bidders[n % len(bidders)].headers, "maximum_cents": maximums[n]}
        for n in range(count)
    ]
    sends = Counter(n % len(bidders) for n in range(count))
    proof.check(
        "no account is planned more than 20 bids in the 60 seconds",
        True,
        max(sends.values()) <= 20,
    )
    spread_ms = want["watch_spread_seconds"] * 1000
    run = k6(
        "close.js",
        {
            **INSIDE,
            "auction_id": lot.auction_id,
            "lot_number": lot.number,
            "watchers": want["watchers"],
            # Every watcher is on before the first bid, with 5 seconds to spare.
            "watch_from_ms": start_ms - spread_ms - 5000,
            "watch_spread_ms": spread_ms,
            # Long enough for the last extension and the close, with a minute to spare.
            "watch_until_ms": end_ms + want["extension_ms"] + 60_000,
            "drops": want["drops"],
            "drop_at_ms": start_ms + window_ms // 3,
            "drop_for_ms": want["drop_for_seconds"] * 1000,
            "bids_from_ms": start_ms,
            "gap_ms": 1000 / want["bids_per_second"],
            "bids": plan,
        },
        minutes=15,
    )
    proof.note("k6 says:\n" + run.output)
    proof.check("k6's exit code", 0, run.exit_code)

    answers = sorted(
        (line for line in run.lines if line["kind"] == "bid"), key=lambda a: a["n"]
    )
    watchers = [line for line in run.lines if line["kind"] == "watcher"]
    proof.check("bids sent", count, len(answers))
    if answers:
        first = min(a["sent"] for a in answers)
        last = max(a["sent"] for a in answers)
        proof.note(
            f"The first bid was sent {first - start_ms} ms after the load's start and the last"
            f" {end_ms - last} ms before the end as it stood then."
        )
        proof.check(
            "every bid was sent in the 60 seconds before the end as it stood when the load started",
            True,
            start_ms <= first and last < end_ms,
        )

    # Accepted bids and refusals, counted apart (D-19 a).
    accepted = [a for a in answers if a["status"] == 201]
    refused = [a for a in answers if 400 <= a["status"] < 500]
    unanswered = len(answers) - len(accepted) - len(refused)
    proof.note(f"Accepted: {len(accepted)}. Refused: {len(refused)}.")
    reasons = Counter(str(a["code"]) for a in refused)
    proof.note(f"Refusals by code: {dict(sorted(reasons.items()))}.")
    proof.check("bids with no answer or a server error", want["unanswered"], unanswered)
    proof.check(
        "refusals for bidding too fast", want["too_fast"], reasons.get("too_fast", 0)
    )
    proof.check("at least one bid was accepted", True, bool(accepted))
    within(
        proof,
        "accepted bids answered",
        [a["ms"] for a in accepted],
        want["accepted_ms"],
    )
    proof.note(
        "Refusal answer times, reported only: " + stats([a["ms"] for a in refused])
    )
    proof.check(
        "every accepted bid's receipt says it moved the end",
        True,
        all(a["extended"] for a in accepted),
    )

    status = await stack.wait_closed(
        lot.auction_id, timedelta(milliseconds=want["extension_ms"] + 120_000)
    )
    proof.check("the auction's status after the close", "sold", status)

    # No accepted bid lost: the log holds each once, and nothing else.
    entries = await stack.entries(lot.auction_id)
    logged = [e.data["bid"] for e in entries if e.kind == "bid"]
    receipts = sorted(a["bid_number"] for a in accepted)
    proof.check(
        "bids in the log more than once",
        [],
        sorted(b for b, n in Counter(logged).items() if n > 1),
    )
    proof.check(
        "the log's bids are exactly the accepted ones", receipts, sorted(logged)
    )
    exit_code, output = stack.verify(await stack.log_file(lot.auction_id))
    proof.note("The separate verifier says:\n" + output)
    proof.check("the separate verifier's exit code", want["verifier_exit"], exit_code)

    # The end moves with each accepted bid, and the close comes 2 minutes after the last one.
    bids = sorted((e for e in entries if e.kind == "bid"), key=lambda e: e.sequence)
    (opened,) = [e for e in entries if e.kind == "opened"]
    end = opened.data["ends"]
    wanted = []
    for entry in bids:
        if entry.data["time"] + want["extension_ms"] > end:
            end = entry.data["time"] + want["extension_ms"]
            wanted.append({"bid": entry.data["bid"], "ends": end})
    proof.check(
        "the extensions in the log",
        wanted,
        [e.data for e in entries if e.kind == "extended"],
    )
    row = await stack.row(lot.auction_id)
    if bids:
        proof.check(
            "the final end is 2 minutes after the last accepted bid",
            bids[-1].data["time"] + want["extension_ms"],
            in_ms(row["ends_at"]),
        )
    closes = [e for e in entries if e.kind == "closed"]
    proof.check("closed entries in the log", 1, len(closes))
    if closes:
        late = closes[0].data["time"] - in_ms(row["ends_at"])
        proof.note(f"Closed {late} ms after the final end.")
        proof.check(
            f"the close came within {want['close_within_ms']} ms after the final end",
            True,
            0 <= late <= want["close_within_ms"],
        )

    # The watchers: every one on, each update within a second, and each ending with the result.
    proof.check("watchers that reported", want["watchers"], len(watchers))
    proof.check(
        "watchers that never connected",
        [],
        [w["w"] for w in watchers if w["connects"] < 1],
    )
    proof.check(
        "watchers on before the first bid",
        len(watchers),
        sum(1 for w in watchers if w["on"] is not None and w["on"] < start_ms),
    )
    stayed = [w for w in watchers if not w["dropped"]]
    dropped = [w for w in watchers if w["dropped"]]
    proof.check(
        "watchers that stayed but lost their connection",
        [],
        [w["w"] for w in stayed if w["connects"] != 1],
    )
    counts = {a["bid_number"]: a["bid_count"] for a in accepted}
    when = [
        (e.data["time"], counts[e.data["bid"]]) for e in bids if e.data["bid"] in counts
    ]
    delays: list[float] = []
    for w in stayed:
        delays += update_delays(when, [(m[0], m[1]) for m in w["messages"]], w["on"])
    proof.note("Update delays at the watchers that stayed: " + stats(delays))
    proof.check(
        f"updates that took longer than {want['update_ms']} ms to reach a watcher that stayed",
        0,
        sum(1 for d in delays if d > want["update_ms"]),
    )

    final: list[Any] = [
        "sold",
        row["current_price_cents"],
        row["bid_count"],
        in_ms(row["ends_at"]),
    ]
    proof.note(f"The result: {final}.")
    proof.check(
        "watchers that stayed and did not end with the result",
        [],
        [w["w"] for w in stayed if w["last"] != final],
    )
    proof.check("watchers dropped in the rush", want["drops"], len(dropped))
    proof.check(
        "dropped watchers that did not reconnect",
        [],
        [w["w"] for w in dropped if w["connects"] < 2],
    )
    proof.check(
        "dropped watchers that did not end with the result",
        [],
        [w["w"] for w in dropped if w["last"] != final],
    )


if __name__ == "__main__":
    proof("close", close)
