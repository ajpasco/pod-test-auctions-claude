"""STR-80: `checks/test` runs the browser tests in groups side by side on GitHub.

The tests load `checks/test` without running it and call its `browser_groups` with a stand-in
for Playwright, or with Playwright's own `--list`.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import psycopg
import pytest

from tests.support.servers import ROOT

# Stands in for `playwright test`: says where it runs, writes a row to its own database, waits
# until every group has started, then reads back every row it can see. FAIL_SHARD fails one.
STAND_IN = """
import json, os, sys, time
from pathlib import Path
import psycopg

shard = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--shard=")), "")
with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as db:
    db.execute("CREATE TABLE IF NOT EXISTS str80_probe (shard text)")
    db.execute("INSERT INTO str80_probe VALUES (%s)", (shard,))
    started = Path(os.environ["STR80_STARTED"])
    (started / (shard.replace("/", "-") or "one")).touch()
    deadline = time.monotonic() + 120
    while len(list(started.iterdir())) < int(os.environ["STR80_EXPECT"]):
        if time.monotonic() > deadline:
            sys.exit("the other groups never started")
        time.sleep(0.1)
    seen = [row[0] for row in db.execute("SELECT shard FROM str80_probe")]
print("STR80 " + json.dumps({
    "args": sys.argv[1:],
    "seen": seen,
    **{name: os.environ.get(name) for name in (
        "POD_PORT", "POD_DATABASE", "WEB_PORT", "API_PORT", "LOCAL_PORT", "DATABASE_URL")},
}), flush=True)
if shard and shard == os.environ.get("FAIL_SHARD"):
    print("  x  1 [chromium] > str80.spec.ts:3:5 > the test that fails", flush=True)
    sys.exit(1)
"""


def environment(**changes: str | None) -> dict[str, str]:
    env = {**os.environ, **changes}
    return {name: value for name, value in env.items() if value is not None}


def groups(
    tmp_path: Path, *command: str, expect: int, cwd: Path = ROOT, **changes: str | None
) -> subprocess.CompletedProcess[str]:
    """Loads `checks/test` without running it, then runs `browser_groups <command>`."""
    # Without this line, loading the script would run the whole regression from inside it.
    guard = 'if [[ ${BASH_SOURCE[0]} == "$0" ]]; then main "$@"; fi'
    assert guard in (ROOT / "checks/test").read_text().splitlines()
    started = tmp_path / "started"
    started.mkdir(exist_ok=True)
    return subprocess.run(
        [
            "bash",
            "-c",
            f'source "{ROOT}/checks/test" && browser_groups "$@"',
            "_",
            *command,
        ],
        cwd=cwd,
        env=environment(
            STR80_STARTED=str(started), STR80_EXPECT=str(expect), **changes
        ),
        capture_output=True,
        text=True,
        timeout=600,
    )


def reports(output: str) -> dict[str, dict[str, object]]:
    """Each stand-in's report, by the group label in front of it ("" for no label)."""
    found = {}
    for line in output.splitlines():
        match = re.fullmatch(r"(\[group \d+/\d+\] )?STR80 (.*)", line)
        if match:
            found[(match[1] or "").strip()] = json.loads(match[2])
    return found


@pytest.fixture
def stand_in(tmp_path: Path) -> list[str]:
    script = tmp_path / "stand_in.py"
    script.write_text(STAND_IN)
    return [sys.executable, str(script)]


def test_on_github_three_groups_run_side_by_side_apart(
    tmp_path: Path, stand_in: list[str]
) -> None:
    port, database = int(os.environ["POD_PORT"]), os.environ["POD_DATABASE"]
    done = groups(
        tmp_path,
        *stand_in,
        "--x",
        expect=3,
        GITHUB_ACTIONS="true",
        PLAYWRIGHT_GROUPS=None,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    found = reports(done.stdout)
    assert sorted(found) == ["[group 1/3]", "[group 2/3]", "[group 3/3]"]
    for n in (1, 2, 3):
        report = found[f"[group {n}/3]"]
        own = port + 10 * (n - 1)
        assert report["args"] == ["--x", f"--shard={n}/3"]
        assert report["POD_PORT"] == str(own)
        assert (report["WEB_PORT"], report["API_PORT"], report["LOCAL_PORT"]) == (
            str(own),
            str(own + 1),
            str(own + 2),
        )
        assert report["POD_DATABASE"] == f"{database}_{n}"
        assert str(report["DATABASE_URL"]).endswith(f"/{database}_{n}")
        # Its own database: no group sees another group's row.
        assert report["seen"] == [f"{n}/3"]


def test_a_failing_group_fails_the_step_and_is_named(
    tmp_path: Path, stand_in: list[str]
) -> None:
    done = groups(
        tmp_path,
        *stand_in,
        expect=3,
        GITHUB_ACTIONS="true",
        PLAYWRIGHT_GROUPS=None,
        FAIL_SHARD="2/3",
    )
    assert done.returncode != 0
    assert (
        "[group 2/3]   x  1 [chromium] > str80.spec.ts:3:5 > the test that fails"
        in (done.stdout.splitlines())
    )
    assert "Browser test group 2 of 3 failed." in done.stdout + done.stderr
    # The others still ran to the end.
    assert sorted(reports(done.stdout)) == ["[group 1/3]", "[group 2/3]", "[group 3/3]"]


def test_off_github_one_group_runs_as_today(
    tmp_path: Path, stand_in: list[str]
) -> None:
    done = groups(
        tmp_path,
        *stand_in,
        "--x",
        expect=1,
        GITHUB_ACTIONS=None,
        PLAYWRIGHT_GROUPS=None,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    found = reports(done.stdout)
    assert list(found) == [""]
    assert found[""]["args"] == ["--x"]
    assert found[""]["POD_PORT"] == os.environ["POD_PORT"]
    assert found[""]["DATABASE_URL"] == os.environ["DATABASE_URL"]
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as db:
        db.execute("DROP TABLE str80_probe")


def test_off_github_playwright_groups_asks_for_more(
    tmp_path: Path, stand_in: list[str]
) -> None:
    done = groups(
        tmp_path, *stand_in, expect=2, GITHUB_ACTIONS=None, PLAYWRIGHT_GROUPS="2"
    )
    assert done.returncode == 0, done.stdout + done.stderr
    found = reports(done.stdout)
    assert sorted(found) == ["[group 1/2]", "[group 2/2]"]
    assert [found[f"[group {n}/2]"]["seen"] for n in (1, 2)] == [["1/2"], ["2/2"]]


@pytest.mark.parametrize("asked", ["0", "three", "-1"])
def test_a_wrong_group_count_is_refused(
    tmp_path: Path, stand_in: list[str], asked: str
) -> None:
    done = groups(tmp_path, *stand_in, expect=1, PLAYWRIGHT_GROUPS=asked)
    assert done.returncode == 2
    assert "PLAYWRIGHT_GROUPS" in done.stderr
    assert "STR80" not in done.stdout


def listed(output: str, label: str = "") -> list[str]:
    """The test lines of `playwright test --list`, with the label taken off."""
    names = []
    for line in output.splitlines():
        if not line.startswith(label):
            continue
        line = line[len(label) :]
        if re.match(r"\s+\S+:\d+:\d+ › ", line):
            names.append(line.strip())
    return names


def test_the_groups_list_every_test_once(tmp_path: Path) -> None:
    web = ROOT / "web"
    whole = subprocess.run(
        ["npx", "playwright", "test", "--list"],
        cwd=web,
        env=environment(),
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert whole.returncode == 0, whole.stdout + whole.stderr
    every = listed(whole.stdout)
    total = re.search(r"Total: (\d+) tests? in", whole.stdout)
    assert total and int(total[1]) == len(every) >= 592

    done = groups(
        tmp_path,
        "npx",
        "playwright",
        "test",
        "--list",
        cwd=web,
        expect=3,
        GITHUB_ACTIONS="true",
        PLAYWRIGHT_GROUPS=None,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    parts = [listed(done.stdout, f"[group {n}/3] ") for n in (1, 2, 3)]
    assert all(parts)
    together = [name for part in parts for name in part]
    assert len(together) == len(every)
    # The same names, each in exactly one group.
    assert sorted(together) == sorted(every)


def test_checks_test_runs_playwright_in_groups_after_the_others() -> None:
    script = (ROOT / "checks/test").read_text()
    order = [
        script.index(step)
        for step in (
            "uv run alembic downgrade base",
            "uv run pytest",
            "npm --prefix web run test",
            "checks/skip-slow docs/spec.md",
            "next build",
            "browser_groups npx playwright test",
        )
    ]
    assert order == sorted(order)
