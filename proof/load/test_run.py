"""`proof/run load` on a fresh clone (STR-55): one command, a result file naming the machine, and
exit 0 when every target is met; and a target missed on purpose makes the run exit 1, with the miss
named in the result file.

Each starts the whole Docker Compose setup and the close alone takes over five minutes, so this
takes many minutes. It runs before launch, not on every pull request:

    uv run --directory api pytest ../proof/load/test_run.py
"""

import json
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
NAMES = ("close", "pages", "search")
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
    """Runs `proof/run load [names]` and returns its result file's text."""
    done = subprocess.run(
        [str(clone / "proof" / "run"), "load", *names],
        cwd=clone,
        capture_output=True,
        check=False,
        text=True,
        timeout=HOUR,
    )
    lines = done.stdout.strip().splitlines()
    assert lines, done.stderr[-4000:]
    found = re.fullmatch(r"Result: (proof/results/load/\S+\.md)", lines[-1])
    assert found, done.stdout[-4000:] + done.stderr[-4000:]
    return done, (clone / found[1]).read_text("utf-8")


def test_every_load_proof_meets_its_targets_on_a_fresh_clone(clone: Path) -> None:
    done, result = run(clone)
    assert done.returncode == 0, result[-8000:]
    assert f"commit: {commit()}\n" in result
    assert "result: pass\n" in result
    for name in NAMES:
        assert f"## {name}: Pass\n" in result
        # The machine it ran on, and k6's own version, in each test's output.
        section = result.split(f"## {name}: Pass\n", 1)[1]
        assert re.search(r"Machine: .+CPU", section)
        assert "k6 v" in section
    assert "Accepted: " in result
    assert "Refusal answer times, reported only: " in result
    assert not re.search(r"^Fail", result, re.MULTILINE)


def test_a_missed_target_exits_1_with_the_miss_in_the_result_file(clone: Path) -> None:
    path = clone / "proof" / "load" / "expected.json"
    expected = json.loads(path.read_text("utf-8"))
    # A target no search can meet.
    expected["search"]["answer_ms"] = 1
    path.write_text(json.dumps(expected, indent=2), "utf-8")
    try:
        done, result = run(clone, "search")
    finally:
        subprocess.run(["git", "checkout", "--", str(path)], cwd=clone, check=True)
    assert done.returncode == 1
    assert "result: fail (1 of 1 failed)\n" in result
    assert "## search: Fail\n" in result
    assert re.search(
        r"^Fail: 95% of searches within 1 ms: .+95% within \d+ ms", result, re.MULTILINE
    )
