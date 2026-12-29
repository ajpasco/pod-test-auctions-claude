"""The measures the load proofs share (STR-55), with no setup running. It takes a second:

uv run --directory api pytest ../proof/load/test_measure.py
"""

import itertools
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "support")]

from _load import (
    main_pages,
    percentile,
    rising_maximums,
    search_queries,
    stats,
    update_delays,
    within,
)
from stage import Proof

from app.auctions.increments import increment


def test_the_95th_percentile_is_the_nearest_rank() -> None:
    assert percentile(list(range(1, 101)), 0.95) == 95
    assert percentile([3.0, 1.0, 2.0], 0.95) == 3.0
    assert percentile([7.0], 0.95) == 7.0
    assert percentile([], 0.95) is None


def test_stats_name_the_count_and_the_times() -> None:
    assert stats([]) == "none"
    line = stats([float(n) for n in range(1, 101)])
    assert "100 answers" in line
    assert "median 50 ms" in line
    assert "95% within 95 ms" in line
    assert "slowest 100 ms" in line


def test_a_met_target_passes(capsys: pytest.CaptureFixture[str]) -> None:
    proof = Proof("search")
    assert within(proof, "searches", [100.0] * 95 + [5000.0] * 5, 1000)
    assert (proof.passed, proof.failed) == (1, 0)
    assert "Pass: 95% of searches within 1000 ms" in capsys.readouterr().out


def test_a_missed_target_fails_and_names_the_miss(
    capsys: pytest.CaptureFixture[str],
) -> None:
    proof = Proof("search")
    assert not within(proof, "searches", [100.0] * 94 + [1500.0] * 6, 1000)
    assert (proof.passed, proof.failed) == (0, 1)
    out = capsys.readouterr().out
    assert "Fail: 95% of searches within 1000 ms" in out
    assert "1500 ms" in out


def test_no_times_is_a_miss() -> None:
    proof = Proof("pages")
    assert not within(proof, "loads", [], 2000)
    assert proof.failed == 1


def test_an_update_is_timed_from_its_bid_to_the_first_message_that_holds_it() -> None:
    bids = [(1_000, 1), (1_100, 2), (1_200, 3)]
    # The message at 1,500 holds both the second and the third bid.
    messages = [(900, 0), (1_250, 1), (1_500, 3)]
    assert update_delays(bids, messages, since=950) == [250, 400, 300]


def test_an_update_that_never_came_counts_as_endless() -> None:
    assert update_delays([(1_000, 1), (2_000, 2)], [(1_100, 1)], since=0) == [
        100,
        float("inf"),
    ]


def test_bids_before_a_watcher_joined_are_not_its_updates() -> None:
    assert update_delays(
        [(1_000, 1), (2_000, 2)], [(1_900, 1), (2_100, 2)], since=1_500
    ) == [100]


def test_the_planned_maximums_each_top_the_last_by_an_increment() -> None:
    maximums = rising_maximums(3_000, 100_00)
    assert len(maximums) == 3_000
    assert maximums[0] == 100_00
    for before, after in itertools.pairwise(maximums):
        assert after >= before + increment(before)
    # The highest maximum the app takes (REQ-3 AC9).
    assert maximums[-1] <= 1_000_000_00


def test_the_searches_cover_words_lot_numbers_and_filters() -> None:
    queries = search_queries()
    paths = [q["path"] for q in queries]
    assert len(paths) == len(set(paths))
    assert all(p.startswith("/api/lots?") for p in paths)
    assert any("search=camera" in p for p in paths)
    assert any(
        q["finds"] == "lot" and f"search={q['lot']}" in q["path"] for q in queries
    )
    for part in ("category=", "lowest_price_cents=", "sort=", "show=closed", "page=2"):
        assert any(part in p for p in paths), part


def test_the_main_pages_are_browse_a_lot_and_the_signed_in_ones() -> None:
    pages = main_pages(1_234, 56, "lotline_session=abc")
    paths = {p["path"]: p for p in pages}
    for path in ("/", "/lots/1234", "/profiles/56", "/my-bids", "/watchlist", "/sell"):
        assert path in paths, path
    assert paths["/"]["cookie"] is None
    assert paths["/my-bids"]["cookie"] == "lotline_session=abc"
