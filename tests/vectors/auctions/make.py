"""Writes the saved logs in this folder: real closed auctions, and copies spoiled in one way each.

pytest (api/tests/log/test_checks.py) and Node (web/tests/verify.test.ts) both check every file
here, so the two copies of the checks give the same answers. Run it from api/ after changing it:

    PYTHONPATH=. uv run python ../tests/vectors/auctions/make.py

Each file holds `log`, as **Save log** downloads it, `expected`: the checks that fail, and the
result the page shows, and `marked`: each entry the page and tools/verifier/ name, by its number and
why, as `web/lib/verify/checks.ts` finds them. Python does not name entries, so only Node reads it.

It also writes ../sealed/: logs whose maximums are still sealed, for tools/verifier/'s tests. The app's
page checks only closed lots, so Python's copy of the checks does not read them.
"""

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

from app.auctions.increments import increment
from app.auctions.price import Maximum, standing
from app.log.fingerprints import FIRST_PREVIOUS, body, fingerprint, receipt_code
from app.log.seals import seal

HERE = Path(__file__).parent
SEALED = HERE.parent / "sealed"
SELLER = 0
MINUTE = 60_000
HOUR = 60 * MINUTE
# Dec 19, 2026, 4:00 PM EST, as the mockup's Technics sale.
END = 1_797_714_000_000
EXTENSION = 2 * MINUTE

Log = dict[str, Any]


def salt(name: str, bid: int) -> str:
    return hashlib.sha256(f"{name} {bid}".encode()).hexdigest()


def chained(entries: list[dict[str, Any]], lot: int) -> list[dict[str, Any]]:
    """Numbers the entries and fingerprints each after the one before, as the app's file gives
    them: each names its lot, which its fingerprint covers, and a bid carries its receipt code."""
    previous = FIRST_PREVIOUS
    done = []
    for seq, entry in enumerate(entries, start=1):
        named = entry.get("lot", lot)
        each = {"seq": seq, "kind": entry["kind"], "data": entry["data"]}
        each["previous"] = previous
        each["hash"] = previous = fingerprint(
            previous, body(lot=named, seq=seq, kind=entry["kind"], data=entry["data"])
        )
        each["lot"] = named
        is_bid = entry["kind"] == "bid"
        each["code"] = (
            receipt_code(entry["data"]["bid"], each["hash"]) if is_bid else None
        )
        done.append(each)
    return done


def auction(
    name: str,
    start: int,
    bids: list[tuple[int, int, int]],
    *,
    lot: int,
    title: str,
    closed_at: int | None = None,
    status: str | None = None,
) -> Log:
    """A closed auction's saved log, as the app writes it. Each bid is a bidder number, a maximum
    and a time, and a bid in the last two minutes moves the end."""
    entries: list[dict[str, Any]] = [
        {
            "kind": "opened",
            "data": {
                "start": start,
                "starts": END - 3 * 24 * HOUR,
                "ends": END,
                "seller": SELLER,
            },
        }
    ]
    end = END
    shown = []
    for number, (bidder, maximum, time) in enumerate(bids, start=1):
        salted = salt(name, number)
        entries.append(
            {
                "kind": "bid",
                "data": {
                    "bid": number,
                    "bidder": bidder,
                    "time": time,
                    "seal": seal(maximum, salted),
                },
            }
        )
        shown.append({"bid": number, "maximum": maximum, "salt": salted})
        if time < end < time + EXTENSION:
            end = time + EXTENSION
            entries.append({"kind": "extended", "data": {"bid": number, "ends": end}})
    winner = price = None
    result = (
        standing([Maximum(bidder, maximum) for bidder, maximum, _ in bids], start)
        if bids
        else None
    )
    if status == "live":
        # Still running: the price shown is the current one, and nothing is revealed.
        price = result.price_cents if result else start
    elif status == "cancelled":
        entries.append(
            {
                "kind": "cancelled",
                "data": {"time": END - HOUR, "reason": "Removed by an admin"},
            }
        )
    else:
        if result:
            entries.append({"kind": "revealed", "data": {"bids": shown}})
            winner, price = result.leader, result.price_cents
        closed = closed_at if closed_at is not None else end
        entries.append(
            {
                "kind": "closed",
                "data": {"time": closed, "winner": winner, "price": price},
            }
        )
        status = "sold" if bids else "unsold"
    return {
        "lot": lot,
        "title": title,
        "status": status,
        "saved_at": "2026-12-20T12:00:00Z",
        "start": start,
        "winner": winner,
        "price": price,
        "public_copy_url": None,
        "entries": chained(entries, lot),
    }


def expected(
    log: Log, bids: list[tuple[int, int, int]], failed: list[str] | None = None
) -> dict[str, Any]:
    """What the checks find: those that fail, and the result they show."""
    found: dict[str, Any] = {
        "failed": failed or [],
        "bids": len(bids),
        "winner": log["winner"],
        "price": log["price"],
        "winning_maximum": None,
        "runner_up_maximum": None,
        "increment": None,
        "final_fingerprint": log["entries"][-1]["hash"],
    }
    if bids:
        best = {}
        for bidder, maximum, _ in bids:
            best[bidder] = max(best.get(bidder, 0), maximum)
        found["winning_maximum"] = best.pop(log["winner"])
        if best:
            found["runner_up_maximum"] = max(best.values())
            found["increment"] = increment(found["runner_up_maximum"])
    return found


# The sample data's Technics sale (api/app/seed/closed.py): Maximiliana is Bidder 1, the garage 2,
# Ines 3 and Priya 4. Priya's $790 beats Ines's $770, and the $10 increment makes the price $780.
TECHNICS_BIDS = [
    (1, 400_00, END - 70 * HOUR),
    (2, 450_00, END - 60 * HOUR),
    (1, 500_00, END - 50 * HOUR),
    (3, 550_00, END - 40 * HOUR),
    (2, 600_00, END - 30 * HOUR),
    (4, 650_00, END - 20 * HOUR),
    (1, 700_00, END - 10 * HOUR),
    (3, 770_00, END - 2 * HOUR),
    (4, 790_00, END - HOUR),
]
TECHNICS = {"lot": 1254, "title": "Technics SL-1200 MK2"}

# Bidders 1 and 2 tie at $200, so the earlier leads. Bidder 1 raises their own lead. Bidder 3 ties
# at $250 in the last two minutes, which moves the end. Two more late bids move it twice more, and
# Bidder 2's $300 holds against Bidder 1's equal, later $300.
EXTENDED_BIDS = [
    (1, 200_00, END - 10 * HOUR),
    (2, 200_00, END - 9 * HOUR),
    (1, 250_00, END - 8 * HOUR),
    (3, 250_00, END - 90_000),
    (2, 300_00, END - 30_000),
    (1, 300_00, END + 60_000),
]
EXTENDED = {"lot": 1255, "title": "Braun SK 4 record player"}


def rehashed(log: Log) -> Log:
    """The log fingerprinted again after a change, as a dishonest server would."""
    log["entries"] = chained(log["entries"], log["lot"])
    return log


def seq_of(log: Log, bid: int) -> int:
    """The entry number of bid `bid`."""
    return next(
        each["seq"]
        for each in log["entries"]
        if each["kind"] == "bid" and each["data"]["bid"] == bid
    )


def last(log: Log) -> int:
    seq: int = log["entries"][-1]["seq"]
    return seq


def with_bid(
    log_name: str,
    bids: list[tuple[int, int, int]],
    extra: tuple[int, int, int],
    place: int,
) -> tuple[Log, list[tuple[int, int, int]]]:
    more = [*bids[:place], extra, *bids[place:]]
    return auction(log_name, 400_00, more, **TECHNICS, closed_at=END), more


def write(
    name: str,
    log: Log,
    found: dict[str, Any],
    about: str,
    marked: list[tuple[int, str]] | None = None,
    folder: Path = HERE,
) -> None:
    file = folder / f"{name}.json"
    content = {
        "name": about,
        "log": log,
        "expected": found,
        "marked": [{"seq": seq, "why": why} for seq, why in marked or []],
    }
    file.write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", "utf-8")


def main() -> None:
    technics = auction("technics", 400_00, TECHNICS_BIDS, **TECHNICS)
    write("technics", technics, expected(technics, TECHNICS_BIDS), "the Technics sale")

    lamp = auction("lamp", 45_00, [], lot=1249, title="Paper table lamp, 1970s")
    write("no-bids", lamp, expected(lamp, []), "a lot with no bids")

    one_bid = [(1, 350_00, END - 5 * HOUR), (1, 420_00, END - 4 * HOUR)]
    one = auction("one", 250_00, one_bid, lot=1256, title="Olivetti Lettera 22")
    write(
        "one-bidder",
        one,
        expected(one, one_bid),
        "one bidder only, who raised their maximum",
    )

    extended = auction("extended", 100_00, EXTENDED_BIDS, **EXTENDED)
    write(
        "extensions-ties-raise",
        extended,
        expected(extended, EXTENDED_BIDS),
        "an auction with extensions, ties and a leader's raise",
    )

    # Spoiled copies. Each one fails one check, unless it says otherwise.
    changed = copy.deepcopy(technics)
    changed["entries"][3]["data"]["time"] += 1
    write(
        "bad-changed",
        changed,
        expected(technics, TECHNICS_BIDS, ["chain"]),
        "an entry changed after it was written",
        [(4, "break")],
    )

    # Bid 1's entry left out, and the reveal written again without it, so its maximums still
    # match their seals and give the same result: only the chain shows the gap.
    missing = copy.deepcopy(technics)
    del missing["entries"][1]
    reveal = next(each for each in missing["entries"] if each["kind"] == "revealed")
    reveal["data"]["bids"] = reveal["data"]["bids"][1:]
    write(
        "bad-missing",
        missing,
        expected(missing, TECHNICS_BIDS[1:], ["chain"]),
        "an entry left out",
        [(3, "break"), (reveal["seq"], "break")],
    )

    # The first extended entry, for BUG-186's case below.
    first_extension = next(
        i for i, each in enumerate(extended["entries"]) if each["kind"] == "extended"
    )

    swapped = copy.deepcopy(technics)
    entries = swapped["entries"]
    entries[4], entries[5] = entries[5], entries[4]
    write(
        "bad-swapped",
        swapped,
        expected(technics, TECHNICS_BIDS, ["chain"]),
        "two entries swapped",
        # Each follows an entry it was not written after.
        [(5, "break"), (6, "break"), (7, "break")],
    )

    late, late_bids = with_bid(
        "late", TECHNICS_BIDS, (2, 410_00, END + 1_000), len(TECHNICS_BIDS)
    )
    late["entries"][-1]["data"]["time"] = END + 2_000
    rehashed(late)
    write(
        "bad-late",
        late,
        expected(late, late_bids, ["late"]),
        "a bid after the end",
        [(seq_of(late, 10), "late")],
    )

    wrong_salt = copy.deepcopy(technics)
    revealed = next(
        each for each in wrong_salt["entries"] if each["kind"] == "revealed"
    )
    revealed["data"]["bids"][5]["salt"] = salt("someone else", 6)
    rehashed(wrong_salt)
    write(
        "bad-salt",
        wrong_salt,
        expected(wrong_salt, TECHNICS_BIDS, ["seals"]),
        "a salt that does not open its seal",
        [(seq_of(wrong_salt, 6), "seal")],
    )

    wrong_price = copy.deepcopy(technics)
    wrong_price["entries"][-1]["data"]["price"] = 790_00
    wrong_price["price"] = 790_00
    rehashed(wrong_price)
    write(
        "bad-price",
        wrong_price,
        expected(wrong_price, TECHNICS_BIDS, ["rules"]),
        "a price the rules do not give",
        [(last(wrong_price), "result")],
    )

    # $480 was a maximum the seller could have entered then, so only the seller check fails.
    seller, seller_bids = with_bid(
        "seller", TECHNICS_BIDS, (SELLER, 480_00, END - 45 * HOUR), 3
    )
    write(
        "bad-seller",
        seller,
        expected(seller, seller_bids, ["seller"]),
        "a bid from the seller",
        [(seq_of(seller, 4), "seller")],
    )

    # REQ-19 AC2: an entry of another lot, fingerprinted as that lot's, so only its lot differs.
    other_lot = copy.deepcopy(technics)
    other_lot["entries"][3]["lot"] = 1300
    rehashed(other_lot)
    write(
        "bad-lot",
        other_lot,
        expected(other_lot, TECHNICS_BIDS, ["chain"]),
        "an entry that names another lot",
        [(4, "break")],
    )

    # REQ-20 AC3: a receipt code that is not the bid's number and fingerprint.
    wrong_code = copy.deepcopy(technics)
    wrong_code["entries"][5]["code"] = "5-000000000000"
    write(
        "bad-code",
        wrong_code,
        expected(technics, TECHNICS_BIDS, ["chain"]),
        "a bid whose code does not match its number and fingerprint",
        [(6, "break")],
    )

    # REQ-20 AC2: a starting price that is not the opened entry's.
    wrong_start = copy.deepcopy(technics)
    wrong_start["start"] = 450_00
    write(
        "bad-start",
        wrong_start,
        expected(technics, TECHNICS_BIDS, ["chain"]),
        "a starting price that differs from the opened entry's",
        [(1, "break")],
    )

    # REQ-20 AC3: a sold file whose price is not the result; the log itself is as written.
    file_price = copy.deepcopy(technics)
    file_price["price"] = 790_00
    write(
        "bad-file-price",
        file_price,
        {**expected(technics, TECHNICS_BIDS, ["rules"])},
        "a sold file whose price differs from the result",
        [(last(file_price), "result")],
    )

    # BUG-186: a bid in the last two minutes with no extension after it, fingerprinted again.
    no_extension = copy.deepcopy(extended)
    del no_extension["entries"][first_extension]
    rehashed(no_extension)
    write(
        "bad-no-extension",
        no_extension,
        expected(no_extension, EXTENDED_BIDS, ["late"]),
        "a bid in the last two minutes that did not extend the end",
        [(seq_of(no_extension, 4), "late")],
    )

    # BUG-186: Bidder 2's $405 came when the lowest they could enter was $470.
    below, below_bids = with_bid(
        "below", TECHNICS_BIDS, (2, 405_00, END - 45 * HOUR), 3
    )
    write(
        "bad-below-minimum",
        below,
        expected(below, below_bids, ["late"]),
        "a bid below the lowest maximum allowed when it came",
        [(seq_of(below, 4), "late")],
    )

    # BUG-193: bid 5's time is before bid 4's.
    backwards = copy.deepcopy(technics)
    backwards["entries"][seq_of(backwards, 5) - 1]["data"]["time"] = END - 45 * HOUR
    rehashed(backwards)
    write(
        "bad-backwards",
        backwards,
        expected(backwards, TECHNICS_BIDS, ["late"]),
        "a bid time earlier than the bid before it",
        [(seq_of(backwards, 5), "late")],
    )

    # BUG-193: bid 1 came a second before the auction opened.
    early = copy.deepcopy(technics)
    opens = early["entries"][0]["data"]["starts"]
    early["entries"][seq_of(early, 1) - 1]["data"]["time"] = opens - 1_000
    rehashed(early)
    write(
        "bad-before-open",
        early,
        expected(early, TECHNICS_BIDS, ["late"]),
        "a bid before the auction opened",
        [(seq_of(early, 1), "late")],
    )

    sealed()


def sealed() -> None:
    """Logs whose maximums are still sealed: only the chain can be checked, and no result is
    claimed."""
    SEALED.mkdir(exist_ok=True)
    nothing = {
        "bids": 0,
        "winner": None,
        "price": None,
        "winning_maximum": None,
        "runner_up_maximum": None,
        "increment": None,
    }
    live = auction("live", 400_00, TECHNICS_BIDS[:5], **TECHNICS, status="live")
    found = {**nothing, "ran": ["chain"], "failed": [], "bids": 5}
    write(
        "live",
        live,
        found,
        "the Technics sale while live, after five bids",
        folder=SEALED,
    )

    cancelled = auction(
        "cancelled", 400_00, TECHNICS_BIDS[:2], **TECHNICS, status="cancelled"
    )
    found = {**nothing, "ran": ["chain"], "failed": [], "bids": 2}
    write(
        "cancelled", cancelled, found, "a lot cancelled after two bids", folder=SEALED
    )

    changed = copy.deepcopy(live)
    changed["entries"][2]["data"]["time"] += 1
    found = {**nothing, "ran": ["chain"], "failed": ["chain"], "bids": 5}
    write(
        "live-changed",
        changed,
        found,
        "a live log with an entry changed after it was written",
        [(3, "break")],
        folder=SEALED,
    )


if __name__ == "__main__":
    main()
