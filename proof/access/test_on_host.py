"""`proof/access/on-host`, the launch check of BUG-76, runs with none of the app's settings.

It is run against the proof setup of a fresh clone, as if that were the host: only DATABASE_URL,
the two addresses and a few rounds are set, and `APP_ENV` is not. Afterwards the database writes
again, the queue takes jobs, the trigger and its function are gone, and every account and email
the probe made is at Postmark's blackhole domain. It starts the whole Docker Compose setup, so it
takes many minutes and runs before launch, not on every pull request:

    uv run --directory api pytest ../proof/access/test_on_host.py
"""

import os
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import httpx
import psycopg
import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_run import HOUR, clone, commit

__all__ = ["clone"]

BLACKHOLE = re.compile(r"test\+[a-z0-9-]+@blackhole\.postmarkapp\.com")
SETTINGS = (
    "PROOF_PROJECT",
    "DATABASE_URL",
    "PROOF_API1_PORT",
    "APP_HOST",
    "LOCAL_SERVICES_URL",
)


@pytest.fixture(scope="module")
def setup(clone: Path) -> Iterator[dict[str, str]]:
    """The proof setup, started from the clone, and the settings that reach it."""
    shown = subprocess.run(
        [
            "bash",
            "-c",
            ". proof/support/env.sh && printf '%s\\n' "
            + " ".join(f'"${name}"' for name in SETTINGS),
        ],
        cwd=clone,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    found = dict(zip(SETTINGS, shown, strict=True))
    compose = [
        "docker",
        "compose",
        "--file",
        "proof/compose.yaml",
        "--project-name",
        found["PROOF_PROJECT"],
    ]
    started = subprocess.run(
        [
            "bash",
            "-c",
            '. proof/support/env.sh && "$@"',
            "up",
            *compose,
            "up",
            "--build",
            "--detach",
            "--wait",
            "--quiet-pull",
        ],
        cwd=clone,
        capture_output=True,
        text=True,
        check=False,
        timeout=HOUR,
    )
    try:
        assert started.returncode == 0, started.stdout[-4000:] + started.stderr[-4000:]
        yield found
    finally:
        subprocess.run(
            [
                "bash",
                "-c",
                '. proof/support/env.sh && "$@"',
                "down",
                *compose,
                "down",
                "--volumes",
                "--remove-orphans",
            ],
            cwd=clone,
            capture_output=True,
            check=False,
            timeout=600,
        )


def test_on_host_runs_with_only_the_database_and_the_addresses(
    clone: Path, setup: dict[str, str]
) -> None:
    environment = {
        name: os.environ[name]
        for name in ("PATH", "HOME", "TMPDIR")
        if name in os.environ
    }
    environment |= {
        "DATABASE_URL": setup["DATABASE_URL"],
        "PROOF_RESET_API": f"http://127.0.0.1:{setup['PROOF_API1_PORT']}",
        "PROOF_RESET_ORIGIN": f"http://{setup['APP_HOST']}",
        "PROOF_RESET_ROUNDS": "2",
    }
    done = subprocess.run(
        [str(clone / "proof" / "access" / "on-host")],
        cwd=clone,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=HOUR,
    )
    lines = done.stdout.strip().splitlines()
    assert lines, done.stderr[-4000:]
    found = re.fullmatch(r"Result: (proof/results/access/\S+-host-\w+\.md)", lines[-1])
    assert found, done.stdout[-4000:] + done.stderr[-4000:]
    result = (clone / found[1]).read_text("utf-8")
    assert done.returncode == 0, result[-8000:]
    assert f"commit: {commit()}\n" in result
    assert "result: pass\n" in result
    assert "## reset_timing: Pass\n" in result
    assert not re.search(r"^Fail", result, re.MULTILINE)
    assert "Settings missing" not in result
    for words in (
        "ALTER DATABASE",
        "RESET default_transaction_read_only;",
        "DROP FUNCTION IF EXISTS proof_refuse_job();",
        "95% range",
    ):
        assert words in result

    # The database is as it was: it writes, the queue takes jobs, and nothing of the probe's is left.
    with psycopg.connect(setup["DATABASE_URL"], autocommit=True) as db:
        assert db.execute("SHOW default_transaction_read_only").fetchone() == ("off",)
        assert db.execute(
            "SELECT count(*) FROM pg_proc WHERE proname = 'proof_refuse_job'"
        ).fetchone() == (0,)
        assert db.execute(
            "SELECT count(*) FROM pg_trigger WHERE tgname = 'proof_refuse_job'"
        ).fetchone() == (0,)
        with db.transaction(force_rollback=True):
            db.execute(
                "INSERT INTO procrastinate_jobs (queue_name, task_name, args, status)"
                " VALUES ('default', 'proof_test_write', '{}', 'succeeded')"
            )
        made = [
            row[0]
            for row in db.execute(
                "SELECT email FROM users WHERE display_name LIKE 'Reset %'"
            )
        ]
    assert len(made) == 2 * 4
    assert [email for email in made if not BLACKHOLE.fullmatch(email)] == []

    # Every reset email went to the blackhole, and the healthy rounds sent some.
    sent = httpx.get(f"{setup['LOCAL_SERVICES_URL']}/sent-mail").json()
    to = [str(message.get("To", "")) for message in sent]
    assert any(BLACKHOLE.fullmatch(each) for each in to)
    assert [each for each in to if not BLACKHOLE.fullmatch(each)] == []
