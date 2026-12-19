"""The price rule and the increment table. Node runs the same vectors in web/tests/price.test.ts."""

import json
from typing import Any

import pytest

from app.auctions import errors
from app.auctions.increments import increment
from app.auctions.price import Maximum, lowest_next, standing
from tests.support.repository import ROOT

VECTORS = ROOT / "tests" / "vectors"
PRICE = json.loads((VECTORS / "price.json").read_text("utf-8"))
INCREMENTS = json.loads((VECTORS / "increments.json").read_text("utf-8"))["increments"]


def maximums(case: dict[str, Any]) -> list[Maximum]:
    return [Maximum(**each) for each in case["maximums"]]


def test_the_increment_on_each_side_of_every_step() -> None:
    assert INCREMENTS
    for case in INCREMENTS:
        assert increment(case["amount_cents"]) == case["increment_cents"], case


@pytest.mark.parametrize("case", PRICE["standings"], ids=lambda case: case["name"])
def test_the_leader_and_the_price(case: dict[str, Any]) -> None:
    result = standing(maximums(case), case["starting_price_cents"])
    assert (result.leader, result.price_cents) == (case["leader"], case["price_cents"])


@pytest.mark.parametrize("case", PRICE["lowest_next"], ids=lambda case: case["name"])
def test_the_lowest_next_maximum(case: dict[str, Any]) -> None:
    lowest = lowest_next(maximums(case), case["starting_price_cents"], case["bidder"])
    assert lowest == case["lowest_cents"]


@pytest.mark.parametrize("case", PRICE["refused"], ids=lambda case: case["name"])
def test_no_price_without_valid_maximums(case: dict[str, Any]) -> None:
    with pytest.raises(getattr(errors, case["error"])):
        standing(maximums(case), case["starting_price_cents"])


def test_no_next_maximum_after_one_below_the_starting_price() -> None:
    with pytest.raises(errors.BelowStartingPrice):
        lowest_next([Maximum(bidder=1, maximum_cents=4999)], 5000, 2)
