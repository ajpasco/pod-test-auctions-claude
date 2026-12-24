"""The checks the verify page runs on a closed auction's saved log (REQ-10 AC4), for the restore
test and `bin/live-check`.

`web/lib/verify/checks.ts` runs the same checks in the browser. The shared logs in
`tests/vectors/auctions/` keep the two giving the same answers. Both read only the saved log, as
**Save log** downloads it, and trust nothing else.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from app.auctions.errors import BelowStartingPrice, NoMaximums
from app.auctions.increments import increment
from app.auctions.price import Maximum, lowest_next, standing
from app.log.errors import NotCanonical
from app.log.fingerprints import FIRST_PREVIOUS, body, fingerprint, receipt_code
from app.log.seals import seal

# In the order the page shows them.
CHECKS = ("chain", "seals", "rules", "late", "seller")

# A bid in the last two minutes moves the end to two minutes after it (REQ-4 AC1).
_EXTENSION_MS = 2 * 60 * 1000

_Entry = Mapping[str, Any]


class _Spoiled(Exception):
    """The log is not one the app could have written, so the check that met it fails."""


# What reading a log that is not the app's can raise.
_UNREADABLE = (
    _Spoiled,
    KeyError,
    IndexError,
    TypeError,
    ValueError,
    AttributeError,
    NotCanonical,
    NoMaximums,
    BelowStartingPrice,
)


@dataclass(frozen=True)
class Verdict:
    """The checks that failed, and the result the log gives."""

    failed: list[str] = field(default_factory=list)
    bids: int = 0
    winner: int | None = None
    price: int | None = None
    winning_maximum: int | None = None
    runner_up_maximum: int | None = None
    increment: int | None = None
    final_fingerprint: str | None = None

    @property
    def passed(self) -> bool:
        return not self.failed


def check(log: Mapping[str, Any]) -> Verdict:
    """Runs every check on a saved log. Never raises: whatever it cannot read fails."""
    given = log.get("entries") if isinstance(log, Mapping) else None
    entries = given if isinstance(given, list) else []
    file = log if isinstance(log, Mapping) else {}
    results = {
        "chain": _passes(_chain, file, entries),
        "seals": _passes(_seals, entries),
        "rules": _passes(_rules, file, entries),
        "late": _passes(_late, entries),
        "seller": _passes(_seller, entries),
    }
    failed = [name for name in CHECKS if not results[name]]
    try:
        return _result(failed, entries)
    except _UNREADABLE:
        return Verdict(failed=failed)


def _passes(test: Any, *given: Any) -> bool:
    try:
        test(*given)
    except _UNREADABLE:
        return False
    return True


def _list(value: object) -> list[Any]:
    if not isinstance(value, list):
        raise _Spoiled
    return value


def _number(value: object) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise _Spoiled
    return value


def _data(entry: _Entry) -> Mapping[str, Any]:
    data = entry["data"]
    if not isinstance(data, Mapping):
        raise _Spoiled
    return data


def _of(entries: Sequence[_Entry], kind: str) -> list[_Entry]:
    return [entry for entry in entries if entry["kind"] == kind]


def _opened(entries: Sequence[_Entry]) -> Mapping[str, Any]:
    if not entries or entries[0]["kind"] != "opened":
        raise _Spoiled
    return _data(entries[0])


def _closed(entries: Sequence[_Entry]) -> Mapping[str, Any]:
    if not entries or entries[-1]["kind"] != "closed":
        raise _Spoiled
    return _data(entries[-1])


def _chain(log: Mapping[str, Any], entries: Sequence[_Entry]) -> None:
    """Entries are unbroken and in order: each is numbered after the one before, carries its
    fingerprint and has its own, names the file's lot, and a bid carries its receipt code. It opens
    at the file's starting price, each bid is numbered after the last, the reveal comes just before
    the close, and the close is last."""
    previous = FIRST_PREVIOUS
    for seq, entry in enumerate(entries, start=1):
        if entry["seq"] != seq or entry["previous"] != previous:
            raise _Spoiled
        if entry["lot"] != log["lot"]:
            raise _Spoiled
        found = fingerprint(
            previous,
            body(lot=entry["lot"], seq=seq, kind=entry["kind"], data=_data(entry)),
        )
        if entry["hash"] != found:
            raise _Spoiled
        is_bid = entry["kind"] == "bid"
        if is_bid and entry["code"] != receipt_code(
            _number(_data(entry)["bid"]), found
        ):
            raise _Spoiled
        previous = found
    if _opened(entries)["start"] != _number(log["start"]):
        raise _Spoiled
    _closed(entries)
    kinds = [entry["kind"] for entry in entries]
    if kinds.count("opened") != 1 or kinds.count("closed") != 1:
        raise _Spoiled
    if "cancelled" in kinds or kinds.count("revealed") > 1:
        raise _Spoiled
    if "revealed" in kinds and kinds.index("revealed") != len(kinds) - 2:
        raise _Spoiled
    numbers = [_data(entry)["bid"] for entry in _of(entries, "bid")]
    if numbers != list(range(1, len(numbers) + 1)):
        raise _Spoiled


def _revealed(entries: Sequence[_Entry]) -> dict[int, Mapping[str, Any]]:
    """Each bid entry by its number, with its revealed maximum and salt. Raises _Spoiled unless
    the reveal gives exactly the logged bids, in bid order."""
    bids = {_number(_data(entry)["bid"]): _data(entry) for entry in _of(entries, "bid")}
    reveals = _of(entries, "revealed")
    if not bids:
        if any(_list(_data(each)["bids"]) for each in reveals):
            raise _Spoiled
        return {}
    if len(reveals) != 1:
        raise _Spoiled
    shown = _list(_data(reveals[0])["bids"])
    if [_number(each["bid"]) for each in shown] != sorted(bids):
        raise _Spoiled
    return {
        number: {
            **bids[number],
            "maximum": _number(each["maximum"]),
            "salt": each["salt"],
        }
        for number, each in zip(sorted(bids), shown, strict=True)
    }


def _seals(entries: Sequence[_Entry]) -> None:
    """Maximums match their seals."""
    for bid in _revealed(entries).values():
        if not isinstance(bid["salt"], str):
            raise _Spoiled
        if seal(bid["maximum"], bid["salt"]) != bid["seal"]:
            raise _Spoiled


def _maximums(entries: Sequence[_Entry]) -> list[Maximum]:
    return [
        Maximum(_number(bid["bidder"]), bid["maximum"])
        for _, bid in sorted(_revealed(entries).items())
    ]


def _rules(log: Mapping[str, Any], entries: Sequence[_Entry]) -> None:
    """The rules give the same winner and price as the closed entry and the file's own record."""
    start = _number(_opened(entries)["start"])
    closed = _closed(entries)
    maximums = _maximums(entries)
    if maximums:
        found = standing(maximums, start)
        given: tuple[int | None, int | None] = (found.leader, found.price_cents)
    else:
        given = (None, None)
    if (closed["winner"], closed["price"]) != given:
        raise _Spoiled
    if (log.get("winner"), log.get("price")) != given:
        raise _Spoiled


def _late(entries: Sequence[_Entry]) -> None:
    """No bids after the end, or before the opening, and bid times never go back. A bid in the last
    two minutes is followed by the extension it gives, and the end moves only by such an extension
    (REQ-4 AC1). Each bid is at least the lowest maximum allowed when it came (BUG-186, BUG-193)."""
    opened = _opened(entries)
    end, starts = _number(opened["ends"]), _number(opened["starts"])
    last_bid: Mapping[str, Any] | None = None
    owed = False
    for entry in entries:
        data = _data(entry)
        if entry["kind"] == "extended":
            moved = _number(data["ends"])
            if last_bid is None or data["bid"] != last_bid["bid"]:
                raise _Spoiled
            if moved != last_bid["time"] + _EXTENSION_MS or moved <= end:
                raise _Spoiled
            end, owed = moved, False
        elif owed:
            raise _Spoiled
        last_bid = None
        if entry["kind"] == "bid":
            time = _number(data["time"])
            if time >= end or time < starts:
                raise _Spoiled
            last_bid, owed = data, end < time + _EXTENSION_MS
    if owed:
        raise _Spoiled
    bids = sorted(
        (_data(entry) for entry in _of(entries, "bid")),
        key=lambda data: _number(data["bid"]),
    )
    times = [_number(data["time"]) for data in bids]
    if times != sorted(times):
        raise _Spoiled
    _minimums(entries, _number(opened["start"]))


def _minimums(entries: Sequence[_Entry], start: int) -> None:
    """Each revealed maximum is at least the lowest one its bidder could enter at that moment. A
    reveal that cannot be read, or that does not match its seals, is the seals check's to fail."""
    try:
        bids = sorted(_revealed(entries).items())
        _seals(entries)
    except _UNREADABLE:
        return
    before: list[Maximum] = []
    for _, bid in bids:
        bidder = _number(bid["bidder"])
        if bid["maximum"] < lowest_next(before, start, bidder):
            raise _Spoiled
        before.append(Maximum(bidder, bid["maximum"]))


def _seller(entries: Sequence[_Entry]) -> None:
    """No bids from the seller."""
    seller = _number(_opened(entries)["seller"])
    if any(_data(entry)["bidder"] == seller for entry in _of(entries, "bid")):
        raise _Spoiled


def _result(failed: list[str], entries: list[_Entry]) -> Verdict:
    """The result to show: the recorded winner and price, and the maximums behind them."""
    closed = _closed(entries)
    winner, price = closed["winner"], closed["price"]
    found = Verdict(
        failed=failed,
        bids=len(_of(entries, "bid")),
        winner=winner,
        price=price,
        final_fingerprint=entries[-1]["hash"],
    )
    if winner is None:
        return found
    best: dict[int, int] = {}
    try:
        for bidder, maximum in _maximums(entries):
            best[bidder] = max(best.get(bidder, 0), maximum)
    except _UNREADABLE:
        return found
    winning = best.pop(winner, None)
    runner_up = max(best.values(), default=None)
    return Verdict(
        failed=failed,
        bids=found.bids,
        winner=winner,
        price=price,
        winning_maximum=winning,
        runner_up_maximum=runner_up,
        increment=None if runner_up is None else increment(runner_up),
        final_fingerprint=found.final_fingerprint,
    )
