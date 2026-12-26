"""The reset timing probe's measures can see the lean they look for (BUG-76, STR-54's review).

Needs nothing running:

    uv run --directory api pytest ../proof/access/test_measures.py
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1] / "support"))
sys.path.insert(0, str(Path(__file__).parents[2] / "api"))

from reset_timing import longer, longer_range, p_value, smallest_lean

WANT = json.loads((Path(__file__).parent / "expected.json").read_text("utf-8"))[
    "reset_timing"
]


def leaning(rounds: int, share: float) -> tuple[list[float], list[float]]:
    """Two sets of times in which the first is higher in as near `share` of pairs as can be."""
    without = [float(i) for i in range(rounds)]
    best = min(
        (abs(longer([i + shift / 4 for i in without], without) - share), shift)
        for shift in range(4 * rounds)
    )[1]
    return [i + best / 4 for i in without], without


def test_a_host_run_finds_a_70_percent_lean() -> None:
    rounds = WANT["host_rounds_per_kind"]
    known, unknown = leaning(rounds, 0.70)
    assert longer(known, unknown) == pytest.approx(0.70, abs=0.01)
    assert p_value(known, unknown) < WANT["least_p"]
    assert p_value(unknown, known) < WANT["least_p"]
    low, high = longer_range(known, unknown)
    assert 0.5 < low < 0.70 < high < 1


def test_a_host_run_passes_no_lean() -> None:
    rounds = WANT["host_rounds_per_kind"]
    known, unknown = leaning(rounds, 0.50)
    assert p_value(known, unknown) >= WANT["least_p"]
    low, high = longer_range(known, unknown)
    assert low < 0.5 < high


def test_the_smallest_lean_printed_is_what_the_check_finds() -> None:
    rounds = WANT["host_rounds_per_kind"]
    smallest = smallest_lean(rounds, rounds, WANT["least_p"])
    assert smallest < 0.70
    above, unknown = leaning(rounds, smallest + 0.01)
    below, _ = leaning(rounds, smallest - 0.01)
    assert p_value(above, unknown) < WANT["least_p"] <= p_value(below, unknown)
