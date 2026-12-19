"""What is for a developer's computer only refuses to run with production settings."""

import os
import subprocess
import sys

import httpx
import pytest

from tests.support.servers import API, ROOT, port, run, running, status, wait_until

COMMANDS = [
    ["bin/sample-data"],
    ["bin/sent-mail"],
    ["bin/sample-session", "priya@example.com"],
]
MODULES = [
    ["local"],
    ["local.database", "reset"],
    ["local.session", "priya@example.com"],
    ["app.seed.sample"],
]


def production(**changes: str) -> dict[str, str]:
    env = {**os.environ, **changes}
    if "APP_ENV" not in changes:
        del env["APP_ENV"]
    return env


@pytest.mark.parametrize("command", COMMANDS, ids=lambda command: command[0])
@pytest.mark.parametrize(
    "changes", [{}, {"APP_ENV": "production"}], ids=["unset", "production"]
)
def test_commands_refuse_production(
    command: list[str], changes: dict[str, str]
) -> None:
    done = run(*command, env=production(**changes))
    assert done.returncode != 0
    assert "only on a developer's computer" in done.stderr


@pytest.mark.parametrize("command", COMMANDS, ids=lambda command: command[0])
def test_one_production_setting_is_enough_to_refuse(command: list[str]) -> None:
    env = {
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
        "DATABASE_URL": "made-up",
    }
    done = run(*command, env=env)
    assert done.returncode != 0
    assert "only on a developer's computer" in done.stderr
    assert "DATABASE_URL" in done.stderr


@pytest.mark.parametrize("module", MODULES, ids=lambda module: module[0])
def test_modules_refuse_production(module: list[str]) -> None:
    env = production()
    del env["LOCAL_SERVICES_URL"]
    done = subprocess.run(
        [sys.executable, "-m", *module],
        cwd=API,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert done.returncode != 0
    assert "only on a developer's computer" in done.stderr


def test_sent_mail_prints_what_was_sent() -> None:
    address = f"http://127.0.0.1:{port(2)}"
    with running("local"):
        wait_until(lambda: status(f"{address}/healthz") == 200)
        sent = httpx.post(
            f"{address}/postmark/email",
            headers={"X-Postmark-Server-Token": "made-up"},
            json={
                "From": "hello@example.com",
                "To": "priya@example.com",
                "Subject": "You've been outbid",
                "TextBody": "Lot 1268 has a higher bid.",
            },
        )
        assert sent.status_code == 200
        assert sent.json()["ErrorCode"] == 0
        assert sent.json()["MessageID"]

        done = run("bin/sent-mail", env=dict(os.environ))
    assert done.returncode == 0
    for text in (
        "priya@example.com",
        "You've been outbid",
        "Lot 1268 has a higher bid.",
    ):
        assert text in done.stdout


def test_sent_mail_says_when_nothing_is_running() -> None:
    done = run("bin/sent-mail", env=dict(os.environ))
    assert done.returncode != 0
    assert "bin/dev" in done.stderr


def test_setup_changes_nothing_the_second_time() -> None:
    def state() -> str:
        heads = run(
            *("uv", "run", "--directory", "api", "alembic", "current", "--check-heads"),
            env=dict(os.environ),
        )
        assert heads.returncode == 0, heads.stderr
        files = run("git", "status", "--porcelain", env=dict(os.environ)).stdout
        installed = (ROOT / "web/node_modules/.package-lock.json").stat().st_mtime_ns
        return f"{heads.stdout}{files}{installed}"

    assert run("bin/setup", env=dict(os.environ)).returncode == 0
    before = state()
    assert run("bin/setup", env=dict(os.environ)).returncode == 0
    assert state() == before
