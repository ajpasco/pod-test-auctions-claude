"""The release scripts, the skip rule for slow tests, and the kit's secret checks."""

import os
from pathlib import Path

import pytest

from tests.support.servers import ROOT, Recorder, run

COMMIT = "4f0c1d2"


def hosts(api: Recorder, web: Recorder) -> dict[str, str]:
    """What the release scripts need: the two addresses. Local mode uses http."""
    return {
        **{name: os.environ[name] for name in ("PATH", "HOME")},
        "APP_ENV": "local",
        "API_HOST": api.address,
        "APP_HOST": web.address,
    }


@pytest.fixture
def web() -> object:
    with Recorder() as server:
        yield server


def test_deployed_commit_prints_the_commit_both_apps_run(
    recorder: Recorder, web: Recorder
) -> None:
    recorder.answers["/version"] = web.answers["/version"] = (
        200,
        f'{{"commit":"{COMMIT}"}}',
    )
    done = run("bin/deployed-commit", env=hosts(recorder, web))
    assert (done.returncode, done.stdout) == (0, f"{COMMIT}\n")


@pytest.mark.parametrize(
    "answer", [(200, '{"commit":"0aa1bb2"}'), (500, ""), (200, "<html>a page</html>")]
)
def test_deployed_commit_fails_when_the_apps_differ(
    answer: tuple[int, str], recorder: Recorder, web: Recorder
) -> None:
    recorder.answers["/version"] = (200, f'{{"commit":"{COMMIT}"}}')
    web.answers["/version"] = answer
    done = run("bin/deployed-commit", env=hosts(recorder, web))
    assert done.returncode != 0
    assert done.stdout == ""
    assert done.stderr


def test_live_check_passes_when_all_is_healthy(
    recorder: Recorder, web: Recorder
) -> None:
    done = run("bin/live-check", env=hosts(recorder, web))
    assert done.returncode == 0, done.stderr
    assert {path for _, path, _ in recorder.requests} == {"/healthz", "/healthz/worker"}
    assert [path for _, path, _ in web.requests] == ["/healthz"]


@pytest.mark.parametrize(
    ("app", "path"),
    [("api", "/healthz"), ("api", "/healthz/worker"), ("web", "/healthz")],
)
def test_live_check_fails_when_one_is_not(
    app: str, path: str, recorder: Recorder, web: Recorder
) -> None:
    (recorder if app == "api" else web).answers[path] = (503, "{}")
    done = run("bin/live-check", env=hosts(recorder, web))
    assert done.returncode != 0
    assert path in done.stderr


@pytest.mark.parametrize("script", ["bin/deployed-commit", "bin/live-check"])
def test_release_scripts_name_a_missing_address(script: str) -> None:
    env = {name: os.environ[name] for name in ("PATH", "HOME")}
    done = run(script, env={**env, "APP_HOST": "example.com"})
    assert done.returncode != 0
    assert "API_HOST" in done.stderr


SKIPPED = "Slow tests skipped on GitHub; they run on this computer before each merge.\n"


@pytest.mark.parametrize(
    ("where", "on_github", "skipped"),
    [
        ("this computer", True, True),
        ("this computer", False, False),
        ("GitHub", True, False),
        ("GitHub", False, False),
    ],
)
def test_slow_tests_run_where_the_spec_says(
    where: str, on_github: bool, skipped: bool, tmp_path: Path
) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text(
        f"# Spec\n\nFull tests on: {where}\n\nThe line `Full tests on: GitHub` stays.\n"
    )
    env = {"PATH": os.environ["PATH"], "GITHUB_ACTIONS": "true" if on_github else ""}
    done = run("checks/skip-slow", str(spec), env=env)
    assert (done.returncode == 0) is skipped
    assert done.stdout == (SKIPPED if skipped else "")


def test_the_spec_is_read_on_every_run() -> None:
    script = (ROOT / "checks/test").read_text()
    assert "checks/skip-slow docs/spec.md" in script


def test_lint_skips_only_the_unfixed_pillow_advisory() -> None:
    """BUG-138: pillow's CVE-2026-137940 has no fixed version; BUG-139 removes the skip."""
    script = (ROOT / "checks/lint").read_text()
    audits = [line.split() for line in script.splitlines() if "pip-audit" in line]
    audits = [words for words in audits if words[0] != "#"]
    assert audits == [["uv", "run", "pip-audit", "--ignore-vuln", "CVE-2026-137940"]]


@pytest.fixture
def repository(tmp_path: Path) -> dict[str, str]:
    """An empty repository with the kit's hooks, and the environment to use it."""
    env = {
        **{name: os.environ[name] for name in ("PATH", "HOME")},
        "GIT_DIR": str(tmp_path / ".git"),
        "GIT_WORK_TREE": str(tmp_path),
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    for command in (
        ("git", "init", "--quiet", "--initial-branch=main"),
        ("git", "config", "core.hooksPath", str(ROOT / "hooks")),
        ("git", "commit", "--quiet", "--allow-empty", "--message=Start"),
    ):
        assert run(*command, env=env).returncode == 0
    return env


def test_a_made_up_secret_is_refused(repository: dict[str, str]) -> None:
    secret = "AKIA" + "MADEUPMADEUPMADE"
    Path(repository["GIT_WORK_TREE"], "notes.txt").write_text(f"key = {secret}\n")
    assert run("git", "add", "--all", env=repository).returncode == 0

    refused = run("git", "commit", "--message=Add notes", env=repository)
    assert refused.returncode != 0
    assert "possible secret" in refused.stderr
    assert secret not in refused.stderr

    # A commit made without the hook is still caught by the scan CI runs.
    hookless = (
        "git",
        "-c",
        "core.hooksPath=/dev/null",
        "commit",
        "--quiet",
        "--message=Notes",
    )
    assert run(*hookless, env=repository).returncode == 0
    scan = run("bash", "ci/secret-scan.sh", "--commits", "HEAD~1..HEAD", env=repository)
    assert scan.returncode == 1


def test_setup_installed_the_hooks() -> None:
    done = run("git", "config", "core.hooksPath", env=dict(os.environ))
    assert done.stdout == "hooks\n"
