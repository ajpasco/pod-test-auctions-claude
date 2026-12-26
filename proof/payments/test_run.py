"""The payment proofs (STR-54, REQ-17 AC4): `proof/run payments` passes on a fresh clone with its
result file, and an expected amount broken on purpose fails the run and names the check.

Each starts the whole Docker Compose setup, so this takes many minutes. It runs before launch, not
on every pull request:

    uv run --directory api pytest ../proof/payments/test_run.py
"""

import json
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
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
    """Runs `proof/run payments [names]` and returns its result file's text."""
    done = subprocess.run(
        [str(clone / "proof" / "run"), "payments", *names],
        cwd=clone,
        capture_output=True,
        check=False,
        text=True,
        timeout=HOUR,
    )
    lines = done.stdout.strip().splitlines()
    assert lines, done.stderr[-4000:]
    found = re.fullmatch(r"Result: (proof/results/payments/\S+\.md)", lines[-1])
    assert found, done.stdout[-4000:] + done.stderr[-4000:]
    return done, (clone / found[1]).read_text("utf-8")


def test_every_payment_proof_passes_on_a_fresh_clone(clone: Path) -> None:
    done, result = run(clone)
    assert done.returncode == 0, result[-8000:]
    assert f"commit: {commit()}\n" in result
    assert "result: pass\n" in result
    for name in ("repeated", "together"):
        assert f"## {name}: Pass\n" in result
        section = result.split(f"## {name}: Pass\n", 1)[1]
        assert "Pass: payment events stored for the session" in section
        assert "Pass: the fee and the seller's amount add up to the price" in section
    assert not re.search(r"^Fail", result, re.MULTILINE)


def test_a_broken_expected_amount_fails_and_names_the_check(clone: Path) -> None:
    path = clone / "proof" / "payments" / "expected.json"
    expected = json.loads(path.read_text("utf-8"))
    # Half a cent rounded down, which the fee never is.
    expected["repeated"]["fee_cents"] = 617
    path.write_text(json.dumps(expected, indent=2), "utf-8")
    try:
        done, result = run(clone, "repeated")
    finally:
        subprocess.run(["git", "checkout", "--", str(path)], cwd=clone, check=True)
    assert done.returncode == 1
    assert "result: fail (1 of 1 failed)\n" in result
    assert "## repeated: Fail\n" in result
    assert "Fail: the fee, 5% to the cent: expected 617, got 618" in result
