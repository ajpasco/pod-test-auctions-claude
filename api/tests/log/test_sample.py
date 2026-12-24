"""The founder's sample record is a test vector (REQ-19 AC3). A reader that lives only here rebuilds
each record's body and chains them through the app's own fingerprint function. Node does the same in
web/tests/fingerprints.test.ts. The app's verifier reads Lotline's own files, not this shape."""

import json
from typing import Any

from app.log.fingerprints import FIRST_PREVIOUS, fingerprint, receipt_code
from tests.support.repository import ROOT

SAMPLE = ROOT / "tests" / "vectors" / "sample-1268.json"


def read_sample() -> dict[str, Any]:
    found: dict[str, Any] = json.loads(SAMPLE.read_text("utf-8"))
    return found


def rebuilt(sample: dict[str, Any]) -> list[tuple[str, str]]:
    """Each record's fingerprint and code, worked out from its body `{bidder, lot, seal, seq,
    time}` and the fingerprint before it."""
    previous = FIRST_PREVIOUS
    found = []
    for record in sample["bids"]:
        body = {
            "bidder": record["bidder"],
            "lot": sample["lot"],
            "seal": record["seal"],
            "seq": record["seq"],
            "time": record["time"],
        }
        previous = fingerprint(previous, body)
        found.append((previous, receipt_code(record["seq"], previous)))
    return found


def test_the_copy_is_the_founders_sample() -> None:
    assert SAMPLE.read_bytes() == (ROOT / "idea" / "lotline-1268.json").read_bytes()


def test_the_sample_gives_all_19_fingerprints_and_codes() -> None:
    sample = read_sample()
    given = [(record["hash"], record["code"]) for record in sample["bids"]]
    assert len(given) == 19
    assert rebuilt(sample) == given


def test_a_changed_record_changes_its_fingerprint_and_every_one_after() -> None:
    sample = read_sample()
    sample["bids"][9]["time"] += 1
    found = rebuilt(sample)
    given = [(record["hash"], record["code"]) for record in sample["bids"]]
    assert found[:9] == given[:9]
    assert all(
        mine != theirs for mine, theirs in zip(found[9:], given[9:], strict=True)
    )
