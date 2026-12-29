"""The operations proofs (STR-56) on a fresh clone: `proof/operations/run` passes restore, rollback and
deploy with its result file, and a restore of a backup over 24 hours old, or with the wrong
SEAL_KEY, fails and says so.

Each starts the whole Docker Compose setup, so this takes many minutes. It runs before launch, not
on every pull request:

    uv run --directory api pytest ../proof/operations/test_run.py
"""

import os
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


def run(
    clone: Path, *names: str, fault: str = ""
) -> tuple[subprocess.CompletedProcess[str], str]:
    """Runs `proof/operations/run [names]` and returns its result file's text."""
    environment = dict(os.environ)
    environment.pop("PROOF_RESTORE_FAULT", None)
    if fault:
        environment["PROOF_RESTORE_FAULT"] = fault
    done = subprocess.run(
        [str(clone / "proof" / "operations" / "run"), *names],
        cwd=clone,
        env=environment,
        capture_output=True,
        check=False,
        text=True,
        timeout=2 * HOUR,
    )
    lines = done.stdout.strip().splitlines()
    assert lines, done.stderr[-4000:]
    found = re.fullmatch(r"Result: (proof/results/operations/\S+\.md)", lines[-1])
    assert found, done.stdout[-4000:] + done.stderr[-4000:]
    return done, (clone / found[1]).read_text("utf-8")


def section(result: str, name: str) -> str:
    found = re.search(
        rf"^## {name}: \w+\n\n```text\n(.*?)\n```", result, re.MULTILINE | re.DOTALL
    )
    assert found, result[-4000:]
    return found[1]


@pytest.fixture(scope="module")
def passing(clone: Path) -> tuple[subprocess.CompletedProcess[str], str]:
    return run(clone)


def test_every_operations_proof_passes_on_a_fresh_clone(
    passing: tuple[subprocess.CompletedProcess[str], str],
) -> None:
    done, result = passing
    assert done.returncode == 0, result[-8000:]
    assert f"commit: {commit()}\n" in result
    assert re.search(r"^date: \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", result, re.MULTILINE)
    assert "result: pass\n" in result
    for name in ("restore", "rollback", "deploy"):
        assert f"## {name}: Pass\n" in result
    assert not re.search(r"^Fail", result, re.MULTILINE)


def test_the_restore_follows_the_runbook_and_every_log_verifies(
    passing: tuple[subprocess.CompletedProcess[str], str],
) -> None:
    said = section(passing[1], "restore")
    # The steps of docs/deploy.md, as written there.
    assert "Pass: the worker takes the nightly backup" in said
    assert "Pass: the newest backup is at most 24 hours old" in said
    assert "step 3, `createdb --maintenance-db=" in said
    assert "step 3, `pg_restore --exit-on-error --single-transaction" in said
    assert "Pass: step 4: both branches show a revision" in said
    assert "Pass: SEAL_KEY opens every sealed maximum of the backup" in said
    assert "Pass: step 5: bin/live-check passes" in said
    assert "Pass: every auction is restored with its status and log entries" in said
    for status in ("sold", "unsold", "live", "scheduled", "cancelled"):
        assert re.search(
            rf"^Pass: auction \d+ \({status}\): the separate verifier's exit code$",
            said,
            re.MULTILINE,
        )
    assert "Pass: auctions restored of each kind" in said
    assert "Pass: Restore closes later closes after the restore" in said


def test_a_rollback_works_again_within_10_minutes_with_no_bid_lost(
    passing: tuple[subprocess.CompletedProcess[str], str],
) -> None:
    said = section(passing[1], "rollback")
    assert "Pass: the broken release's migration added its column" in said
    assert "Pass: a bid fails on the broken release" in said
    assert (
        "Pass: working again within 600 seconds of the broken release taking traffic"
        in said
    )
    assert "Pass: accepted bids missing from the saved log" in said
    assert "Pass: accepted bids missing from the database" in said
    assert "Pass: the separate verifier's exit code" in said
    # The release before runs on the newer schema.
    assert "Pass: the column is still there after the rollback" in said
    assert "Pass: bids accepted by the release before, on the newer schema" in said
    assert "Pass: bids failed after the rollback" in said
    assert "Pass: pages failed after the rollback" in said
    assert re.search(r"Working again [\d.]+ seconds after", said)


def test_a_deploy_under_traffic_fails_no_page_or_bid_and_closes_once(
    passing: tuple[subprocess.CompletedProcess[str], str],
) -> None:
    said = section(passing[1], "deploy")
    assert "Pass: step 5: bin/live-check passes" in said
    assert "Pass: bin/deployed-commit gives the next release" in said
    assert "Pass: failed bids" in said
    assert "Pass: failed pages" in said
    assert re.search(r"^Pass: the open page shows the new price", said, re.MULTILINE)
    assert "Pass: the open page did not reload" in said
    assert "Pass: Deploy ending lot ends during the deploy" in said
    assert "Pass: closed entries in its log" in said
    assert "Pass: 'You won' emails to the winner" in said
    assert "Pass: 'sold' emails to the seller" in said
    assert "Pass: 'has ended' emails to the other bidder" in said


def test_a_backup_over_24_hours_old_fails_and_says_so(clone: Path) -> None:
    done, result = run(clone, "restore", fault="old-backup")
    assert done.returncode == 1
    assert "result: fail (1 of 1 failed)\n" in result
    assert "## restore: Fail\n" in result
    assert "Fail: the newest backup is at most 24 hours old" in result
    assert re.search(
        r"The backup is too old: backups/\S+ is 2\d\.\d\d hours old", result
    )
    assert "step 3" not in result


def test_a_wrong_seal_key_fails_and_names_the_setting(clone: Path) -> None:
    done, result = run(clone, "restore", fault="wrong-seal-key")
    assert done.returncode == 1
    assert "result: fail (1 of 1 failed)\n" in result
    assert "## restore: Fail\n" in result
    assert "Fail: SEAL_KEY opens every sealed maximum of the backup" in result
    assert "SEAL_KEY is wrong" in result
    assert "step 5" not in result
