"""`proof/run` on a fresh clone (STR-53): one command, a result file and exit 0; and an expected
result broken on purpose makes the run exit 1, with the result file naming the test that failed.

Each starts the whole Docker Compose setup, so this takes many minutes. It runs before launch, not
on every pull request:

    uv run --directory api pytest ../proof/support/test_run.py
"""

import json
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
NAMES = ("rush", "restart", "seller", "tampered")
# A run takes minutes; the image builds of a fresh clone take longer.
HOUR = 3600


def commit() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


@pytest.fixture(scope="module")
def clone(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    """A fresh clone of the commit under test, with nothing but what git holds."""
    target = tmp_path_factory.mktemp("fresh") / "lotline"
    subprocess.run(["git", "clone", "--quiet", str(ROOT), str(target)], check=True)
    subprocess.run(["git", "checkout", "--quiet", commit()], cwd=target, check=True)
    yield target


def run(clone: Path, *names: str) -> tuple[subprocess.CompletedProcess[str], str]:
    """Runs `proof/run auctions [names]` and returns its result file's text."""
    done = subprocess.run(
        [str(clone / "proof" / "run"), "auctions", *names],
        cwd=clone,
        capture_output=True,
        check=False,
        text=True,
        timeout=HOUR,
    )
    lines = done.stdout.strip().splitlines()
    assert lines, done.stderr[-4000:]
    # The result file's path prints last.
    found = re.fullmatch(r"Result: (proof/results/auctions/\S+\.md)", lines[-1])
    assert found, done.stdout[-4000:] + done.stderr[-4000:]
    return done, (clone / found[1]).read_text("utf-8")


def test_every_auction_proof_passes_on_a_fresh_clone(clone: Path) -> None:
    done, result = run(clone)
    assert done.returncode == 0, result[-8000:]
    assert f"commit: {commit()}\n" in result
    assert re.search(r"^date: \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", result, re.MULTILINE)
    assert "result: pass\n" in result
    for name in NAMES:
        assert f"## {name}: Pass\n" in result
    assert not re.search(r"^Fail", result, re.MULTILINE)


def test_a_broken_expected_result_fails_and_names_the_test(clone: Path) -> None:
    path = clone / "proof" / "auctions" / "expected.json"
    expected = json.loads(path.read_text("utf-8"))
    # A refusal the server never gives the seller.
    expected["seller"]["refusal"][0] = 409
    path.write_text(json.dumps(expected, indent=2), "utf-8")
    try:
        done, result = run(clone, "seller")
    finally:
        subprocess.run(["git", "checkout", "--", str(path)], cwd=clone, check=True)
    assert done.returncode == 1
    assert "result: fail (1 of 1 failed)\n" in result
    assert "## seller: Fail\n" in result
    assert "Fail: the seller's bid 1" in result
    assert "expected [409," in result
    assert "Pass" not in result.split("## seller: Fail", 1)[0]
