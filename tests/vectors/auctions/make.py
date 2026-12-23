"""Writes the saved logs in this folder: real closed auctions, and copies spoiled in one way each.

pytest (api/tests/log/test_checks.py) and Node (web/tests/verify.test.ts) both check every file
here, so the two copies of the checks give the same answers. Run it from api/ after changing it:

    PYTHONPATH=. uv run python ../tests/vectors/auctions/make.py

Each file holds `log`, as **Save log** downloads it, and `expected`: the checks that fail, and the
result the page shows.
"""

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

from app.auctions.increments import increment
from app.auctions.price import Maximum, standing
from app.log.fingerprints import FIRST_PREVIOUS, fingerprint
from app.log.seals import seal

HERE = Path(__file__).parent
SELLER = 0
MINUTE = 60_000
HOUR = 60 * MINUTE
# Dec 19, 2026, 4:00 PM EST, as the mockup's Technics sale.
END = 1_797_714_000_000
EXTENSION = 2 * MINUTE

Log = dict[str, Any]


def salt(name: str, bid: int) -> str:
    return hashlib.sha256(f"{name} {bid}".encode()).hexdigest()


def chained(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Numbers the entries and fingerprints each after the one before."""
    previous = FIRST_PREVIOUS
    done = []
    for seq, entry in enumerate(entries, start=1):
        each = {"seq": seq, "kind": entry["kind"], "data": entry["data"]}
        each["previous"] = previous
        each["hash"] = previous = fingerprint(**each)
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
    if bids:
        entries.append({"kind": "revealed", "data": {"bids": shown}})
        result = standing(
            [Maximum(bidder, maximum) for bidder, maximum, _ in bids], start
        )
        winner, price = result.leader, result.price_cents
    closed = closed_at if closed_at is not None else end
    entries.append(
        {"kind": "closed", "data": {"time": closed, "winner": winner, "price": price}}
    )
    return {
        "lot": lot,
        "title": title,
        "status": "sold" if bids else "unsold",
        "saved_at": "2026-12-20T12:00:00Z",
        "winner": winner,
        "price": price,
        "public_copy_url": None,
        "entries": chained(entries),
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
    log["entries"] = chained(log["entries"])
    return log


def with_bid(
    log_name: str,
    bids: list[tuple[int, int, int]],
    extra: tuple[int, int, int],
    place: int,
) -> tuple[Log, list[tuple[int, int, int]]]:
    more = [*bids[:place], extra, *bids[place:]]
    return auction(log_name, 400_00, more, **TECHNICS, closed_at=END), more


def write(name: str, log: Log, found: dict[str, Any], about: str) -> None:
    file = HERE / f"{name}.json"
    content = {"name": about, "log": log, "expected": found}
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

    # Spoiled copies. Each one fails one check.
    changed = copy.deepcopy(technics)
    changed["entries"][3]["data"]["time"] += 1
    write(
        "bad-changed",
        changed,
        expected(technics, TECHNICS_BIDS, ["chain"]),
        "an entry changed after it was written",
    )

    missing = copy.deepcopy(extended)
    # The first extended entry: the next bid still came before the first end.
    first_extension = next(
        i for i, each in enumerate(missing["entries"]) if each["kind"] == "extended"
    )
    del missing["entries"][first_extension]
    write(
        "bad-missing",
        missing,
        expected(extended, EXTENDED_BIDS, ["chain"]),
        "an entry left out",
    )

    swapped = copy.deepcopy(technics)
    entries = swapped["entries"]
    entries[4], entries[5] = entries[5], entries[4]
    write(
        "bad-swapped",
        swapped,
        expected(technics, TECHNICS_BIDS, ["chain"]),
        "two entries swapped",
    )

    late, late_bids = with_bid(
        "late", TECHNICS_BIDS, (2, 410_00, END + 1_000), len(TECHNICS_BIDS)
    )
    late["entries"][-1]["data"]["time"] = END + 2_000
    rehashed(late)
    write("bad-late", late, expected(late, late_bids, ["late"]), "a bid after the end")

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
    )

    seller, seller_bids = with_bid(
        "seller", TECHNICS_BIDS, (SELLER, 420_00, END - 45 * HOUR), 3
    )
    write(
        "bad-seller",
        seller,
        expected(seller, seller_bids, ["seller"]),
        "a bid from the seller",
    )


if __name__ == "__main__":
    main()
