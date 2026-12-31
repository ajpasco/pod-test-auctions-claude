"""STR-87: bin/api-compat fails when a request stops accepting what it took (REQ-31 AC1, AC3).

Each case runs the script in a scratch repository with made-up schemas, as test_scripts.py does.
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.test_scripts import NEWEST, Scratch, changed, made_up_schema, models

BIDS = "POST /api/lots/{lot}/bids"


@pytest.fixture
def scratch(tmp_path: Path) -> Scratch:
    return Scratch(tmp_path)


def closed_bid(schema: dict[str, Any]) -> None:
    """The bid's body refuses any property it does not list."""
    models(schema)["BidIn"]["additionalProperties"] = False


def untyped_token(schema: dict[str, Any]) -> None:
    """The bid's body takes a `token` of any type."""
    models(schema)["BidIn"]["properties"]["token"] = {}


def baseline() -> dict[str, Any]:
    schema = made_up_schema()
    closed_bid(schema)
    untyped_token(schema)
    return schema


def from_baseline(change: Callable[[dict[str, Any]], object]) -> dict[str, Any]:
    schema = baseline()
    change(schema)
    return schema


def remove_closed_property(schema: dict[str, Any]) -> None:
    del models(schema)["BidIn"]["properties"]["note"]


def enum_on_free_query(schema: dict[str, Any]) -> None:
    query = schema["paths"]["/api/lots"]["get"]["parameters"][1]
    query["schema"] = {
        "anyOf": [{"type": "string", "enum": ["lamp", "chair"]}, {"type": "null"}]
    }


def const_on_field(schema: dict[str, Any]) -> None:
    models(schema)["BidIn"]["properties"]["note"]["const"] = "As agreed"


def type_on_untyped(schema: dict[str, Any]) -> None:
    models(schema)["BidIn"]["properties"]["token"] = {"type": "string"}


NARROWED = [
    (remove_closed_property, BIDS, "removed request field note"),
    (
        enum_on_free_query,
        "GET /api/lots",
        'restricted query value q to ["lamp", "chair"]',
    ),
    (const_on_field, BIDS, 'restricted request field note to ["As agreed"]'),
    (type_on_untyped, BIDS, "added type string to request field token"),
]


@pytest.mark.parametrize(("change", "endpoint", "named"), NARROWED)
def test_a_narrowed_request_fails_and_is_named(
    change: Callable[[dict[str, Any]], None],
    endpoint: str,
    named: str,
    scratch: Scratch,
) -> None:
    scratch.release(NEWEST, baseline())
    scratch.commit(from_baseline(change))
    done = scratch.check()
    assert done.returncode != 0
    assert f"{endpoint}\t{named}" in done.stderr


def test_an_open_request_object_may_lose_a_property(scratch: Scratch) -> None:
    # made_up_schema's BidIn has no additionalProperties, so an old client's `note` is still taken.
    scratch.release(NEWEST, made_up_schema())
    scratch.commit(changed(remove_closed_property))
    done = scratch.check()
    assert done.returncode == 0, done.stdout + done.stderr


def test_an_enum_may_gain_a_value(scratch: Scratch) -> None:
    def widen(schema: dict[str, Any]) -> None:
        schema["paths"]["/api/lots"]["get"]["parameters"][0]["schema"]["enum"].append(
            "scheduled"
        )
        models(schema)["BidIn"]["properties"]["kind"]["enum"].append("sealed")

    scratch.release(NEWEST, baseline())
    scratch.commit(from_baseline(widen))
    done = scratch.check()
    assert done.returncode == 0, done.stdout + done.stderr


def test_an_untyped_enum_may_gain_the_type_of_its_values(scratch: Scratch) -> None:
    def untyped(schema: dict[str, Any]) -> None:
        del models(schema)["BidIn"]["properties"]["kind"]["type"]

    scratch.release(NEWEST, from_baseline(untyped))
    scratch.commit(baseline())
    done = scratch.check()
    assert done.returncode == 0, done.stdout + done.stderr


@pytest.mark.parametrize(("change", "endpoint", "named"), NARROWED)
def test_a_listed_narrowing_is_let_through(
    change: Callable[[dict[str, Any]], None],
    endpoint: str,
    named: str,
    scratch: Scratch,
) -> None:
    scratch.release(NEWEST, baseline())
    line = f"{NEWEST}\t{endpoint}\t{named}\tNo client sends it"
    scratch.commit(from_baseline(change), exceptions=f"{line}\n")
    done = scratch.check()
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"honoured exception: {line}" in done.stdout
