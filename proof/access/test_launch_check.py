"""BUG-284: the BUG-76 launch check, `proof/access/on-host`, cannot pass without measuring the reset
path, and a run stopped part way can be put back.

- A PROOF_RESET_ORIGIN the app refuses, or a stopped worker, makes the run fail and say which, and
  it never writes "result: pass".
- A run stopped during the read-only fault prints steps that reconnect or restart the API copies;
  run as printed, each API copy writes again.

Each starts the whole Docker Compose setup, as test_on_host.py does, so it runs before launch, not
on every pull request:

    uv run --directory api pytest ../proof/access/test_launch_check.py
"""

import os
import re
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

import httpx
import psycopg

sys.path.insert(0, str(Path(__file__).parent))

from test_on_host import clone, setup
from test_run import HOUR

__all__ = ["clone", "setup"]

ANSWER = "If that email has an account, a reset link is on its way."
UNDO_INTRO = "Should the run stop during a fault, these put the database back"


def compose(clone: Path, found: dict[str, str], *args: str) -> None:
    subprocess.run(
        [
            "bash",
            "-c",
            '. proof/support/env.sh && "$@"',
            "compose",
            "docker",
            "compose",
            "--file",
            "proof/compose.yaml",
            "--project-name",
            found["PROOF_PROJECT"],
            *args,
        ],
        cwd=clone,
        capture_output=True,
        check=True,
        timeout=600,
    )


def environment(found: dict[str, str], origin: str) -> dict[str, str]:
    kept = {n: os.environ[n] for n in ("PATH", "HOME", "TMPDIR") if n in os.environ}
    return kept | {
        "DATABASE_URL": found["DATABASE_URL"],
        "PROOF_RESET_API": f"http://127.0.0.1:{found['PROOF_API1_PORT']}",
        "PROOF_RESET_ORIGIN": origin,
        "PROOF_RESET_ROUNDS": "2",
    }


def on_host(clone: Path, found: dict[str, str], origin: str) -> tuple[int, str]:
    """Runs on-host as the launch checklist says, and returns its exit code and result file."""
    done = subprocess.run(
        [str(clone / "proof" / "access" / "on-host")],
        cwd=clone,
        env=environment(found, origin),
        capture_output=True,
        text=True,
        check=False,
        timeout=HOUR,
    )
    lines = done.stdout.strip().splitlines()
    assert lines, done.stderr[-4000:]
    result = re.fullmatch(r"Result: (proof/results/access/\S+-host-\w+\.md)", lines[-1])
    assert result, done.stdout[-4000:] + done.stderr[-4000:]
    return done.returncode, (clone / result[1]).read_text("utf-8")


def ask(found: dict[str, str], port: str, email: str) -> httpx.Response:
    return httpx.post(
        f"http://127.0.0.1:{port}/api/password-resets",
        json={"email": email},
        headers={"Origin": f"http://{found['APP_HOST']}"},
        timeout=60,
    )


def worker_answers(found: dict[str, str], until: Callable[[int], bool]) -> int:
    """What /healthz/worker answers once `until` holds, or after two minutes."""
    port = found["PROOF_API1_PORT"]
    for _ in range(60):
        status = httpx.get(f"http://127.0.0.1:{port}/healthz/worker").status_code
        if until(status):
            break
        time.sleep(2)
    return status


def test_a_wrong_origin_fails_and_says_the_answer_was_wrong(
    clone: Path, setup: dict[str, str]
) -> None:
    code, result = on_host(clone, setup, f"http://{setup['APP_HOST']}/")
    assert code == 1
    assert "result: pass" not in result
    assert "result: fail\n" in result
    assert "Fail: healthy: the answer is the one expected.json pins" in result
    assert "The healthy answer is wrong" in result
    # It stops there: no fault was started.
    assert "the database reads but cannot write" not in result


def test_a_stopped_worker_fails_and_says_the_worker_was_wrong(
    clone: Path, setup: dict[str, str]
) -> None:
    compose(clone, setup, "stop", "worker")
    try:
        # Its last heartbeat counts for 30 seconds; then the API says it has stopped.
        assert worker_answers(setup, lambda status: status != 200) != 200
        code, result = on_host(clone, setup, f"http://{setup['APP_HOST']}")
    finally:
        compose(clone, setup, "start", "worker")
    assert code == 1
    assert "result: pass" not in result
    assert "result: fail\n" in result
    assert (
        "Fail: the worker is running before the rounds: /healthz/worker answers"
        in result
    )
    assert "The worker is not running" in result
    assert "healthy: the answer is the same" not in result


def test_a_run_stopped_in_the_read_only_fault_is_put_back_by_its_printed_steps(
    clone: Path, setup: dict[str, str]
) -> None:
    # The worker answers again after the test above restarted it.
    assert worker_answers(setup, lambda status: status == 200) == 200
    running = subprocess.Popen(
        [str(clone / "proof" / "access" / "on-host")],
        cwd=clone,
        env=environment(setup, f"http://{setup['APP_HOST']}"),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    printed: list[str] = []
    try:
        assert running.stdout
        for line in running.stdout:
            printed.append(line)
            if "Pass: the database reads but cannot write: a test write" in line:
                break
        # Stopped part way, with no chance to put anything back.
        os.killpg(running.pid, signal.SIGKILL)
    finally:
        running.wait(timeout=60)
    output = "".join(printed)
    assert "Pass: the database reads but cannot write: a test write" in output, output

    # The steps it printed, as the launch checklist says to run them.
    after = output.split(UNDO_INTRO, 1)[1].splitlines()[1:]
    steps = []
    for line in after:
        if not line.strip().endswith(";"):
            break
        steps.append(line.strip())
    assert any("pg_terminate_backend" in each for each in steps), steps

    with psycopg.connect(setup["DATABASE_URL"], autocommit=True) as db:
        emails = [
            row[0]
            for row in db.execute(
                "SELECT email FROM users WHERE display_name LIKE 'Reset %'"
                " ORDER BY id DESC LIMIT 4"
            )
        ]
    # Each API copy on its own: proof/support/env.sh puts the second next to the first.
    ports = (setup["PROOF_API1_PORT"], str(int(setup["PROOF_API1_PORT"]) + 1))
    # Still read-only: the API copies cannot write.
    before = [
        ask(setup, port, email).status_code
        for port, email in zip(ports, emails[:2], strict=True)
    ]
    assert before == [500, 500], before

    with psycopg.connect(setup["DATABASE_URL"], autocommit=True) as db:
        for each in steps:
            db.execute(each.removesuffix(";").encode())

    time.sleep(2)
    for port, email in zip(ports, emails[2:], strict=True):
        # A pool may meet one connection that was ended; the next request has a new one.
        answers = [ask(setup, port, email) for _ in range(2)]
        assert [(a.status_code, a.json().get("message")) for a in answers][-1] == (
            200,
            ANSWER,
        )
    with psycopg.connect(setup["DATABASE_URL"], autocommit=True) as db:
        assert db.execute("SHOW default_transaction_read_only").fetchone() == ("off",)
        written = db.execute(
            "SELECT count(*) FROM account_tokens t JOIN users u ON u.id = t.user_id"
            " WHERE u.email = ANY(%s)",
            (emails[2:],),
        ).fetchone()
    assert written is not None and written[0] >= 2
    compose(clone, setup, "start", "worker")
