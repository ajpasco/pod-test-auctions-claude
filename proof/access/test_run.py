"""The access proofs (STR-54): every endpoint of `api/openapi.json` has a probe, a new one with no
probe fails the run and is named, and `proof/run access` passes on a fresh clone with its result
file.

The first two need nothing running. The others start the whole Docker Compose setup, so they take
many minutes and run before launch, not on every pull request:

    uv run --directory api pytest ../proof/access/test_run.py
"""

import json
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(Path(__file__).parent))

from _probes import PROBES, missing

HOUR = 3600
NEW = "/api/probe-me/{thing_id}"


def openapi(root: Path = ROOT) -> dict[str, object]:
    found: dict[str, object] = json.loads(
        (root / "api" / "openapi.json").read_text("utf-8")
    )
    return found


def with_a_new_endpoint(document: dict[str, object]) -> dict[str, object]:
    paths = dict(document["paths"])  # type: ignore[call-overload]
    paths[NEW] = {"get": {"operationId": "read_probe_me", "responses": {}}}
    return {**document, "paths": paths}


def test_every_endpoint_has_a_probe() -> None:
    assert missing(openapi()) == ([], [])
    assert len(PROBES) >= 60


def test_a_new_endpoint_with_no_probe_is_named() -> None:
    assert missing(with_a_new_endpoint(openapi())) == ([f"GET {NEW}"], [])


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


def run(clone: Path, *args: str) -> tuple[subprocess.CompletedProcess[str], str]:
    """Runs `proof/run access [names]` and returns its result file's text."""
    done = subprocess.run(
        [str(clone / "proof" / "run"), "access", *args],
        cwd=clone,
        capture_output=True,
        check=False,
        text=True,
        timeout=HOUR,
    )
    lines = done.stdout.strip().splitlines()
    assert lines, done.stderr[-4000:]
    found = re.fullmatch(r"Result: (proof/results/access/\S+\.md)", lines[-1])
    assert found, done.stdout[-4000:] + done.stderr[-4000:]
    return done, (clone / found[1]).read_text("utf-8")


def test_every_access_proof_passes_on_a_fresh_clone(clone: Path) -> None:
    done, result = run(clone)
    assert done.returncode == 0, result[-8000:]
    assert f"commit: {commit()}\n" in result
    assert re.search(r"^date: \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", result, re.MULTILINE)
    assert "result: pass\n" in result
    for name in ("cross_account", "reset_timing"):
        assert f"## {name}: Pass\n" in result
    assert not re.search(r"^Fail", result, re.MULTILINE)
    # Each kind of caller is probed, the draft's resized copies are searched for, and the faults run.
    for words in (
        "as another account",
        "as a visitor",
        "as a suspended account",
        "the victim's private values in the answer",
        "the queue never replies",
        "the database reads but cannot write",
        "the queue refuses jobs",
    ):
        assert words in result


def test_an_endpoint_with_no_probe_fails_the_run_and_is_named(clone: Path) -> None:
    path = clone / "api" / "openapi.json"
    path.write_text(json.dumps(with_a_new_endpoint(openapi(clone)), indent=2), "utf-8")
    try:
        done, result = run(clone, "cross_account")
    finally:
        subprocess.run(["git", "checkout", "--", str(path)], cwd=clone, check=True)
    assert done.returncode == 1
    assert "## cross_account: Fail\n" in result
    assert (
        'Fail: endpoints in api/openapi.json with no probe: expected [], got ["GET '
        + NEW
        + '"]'
    ) in result
