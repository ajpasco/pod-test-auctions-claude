"""Fingerprints of log entries, and the receipt codes made from them, by the founder's formula
(REQ-19): the SHA-256 of the previous fingerprint, as 64 lowercase hex characters, followed directly
by the canonical JSON of the entry's body.

`web/lib/verify/fingerprints.ts` computes the same values. `tests/vectors/` keeps the two equal.
"""

import hashlib
import json
import re
from collections.abc import Mapping

from app.log.errors import NotCanonical

# What the first entry has in place of the fingerprint before it.
FIRST_PREVIOUS = "0" * 64

_HEX = re.compile(r"[0-9a-f]{64}")

# JavaScript's Number.MAX_SAFE_INTEGER. It rounds whole numbers beyond this.
_LARGEST = 2**53 - 1


def canonical(value: object) -> bytes:
    """The one way to write a value as JSON: sorted keys, no spaces, whole numbers only, UTF-8."""
    _check(value)
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return text.encode()


def _check(value: object) -> None:
    match value:
        case None | bool():
            pass
        case int():
            if abs(value) > _LARGEST:
                raise NotCanonical("a number is too large")
        case str():
            _check_text(value)
        case list():
            for item in value:
                _check(item)
        case dict():
            for key, item in value.items():
                # The two languages sort some other characters differently.
                if not isinstance(key, str) or not key.isascii():
                    raise NotCanonical("a key is not ASCII text")
                _check_text(key)
                _check(item)
        case _:
            raise NotCanonical(f"a value is a {type(value).__name__}")


def _check_text(value: str) -> None:
    # PostgreSQL cannot store the first in JSON, and UTF-8 cannot write the second.
    if "\0" in value or any("\ud800" <= character <= "\udfff" for character in value):
        raise NotCanonical("text has a zero character or half of a surrogate pair")


def body(
    *, lot: int | None, seq: int, kind: str, data: Mapping[str, object]
) -> dict[str, object]:
    """What a log entry's fingerprint covers, besides the one before it (REQ-19 AC2)."""
    return {"lot": lot, "seq": seq, "kind": kind, "data": data}


def fingerprint(previous: str, body: Mapping[str, object]) -> str:
    """The SHA-256 of `previous` followed directly by the canonical JSON of `body`. The app's log
    entries pass `body(...)`; the sample's reader in the tests passes the sample's own records."""
    if not isinstance(previous, str) or not _HEX.fullmatch(previous):
        raise NotCanonical(
            "the previous fingerprint is not 64 lowercase hex characters"
        )
    return hashlib.sha256(previous.encode() + canonical(body)).hexdigest()


def receipt_code(bid_number: int, fingerprint: str) -> str:
    """`bid_number` is the bid's place among the auction's bids, not its entry's in the log."""
    return f"{bid_number}-{fingerprint[:12]}"
