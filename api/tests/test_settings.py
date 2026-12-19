"""Production refuses to start without its settings, and never prints a value (REQ-16 AC10)."""

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

from tests.support.servers import API, ROOT, port, running, status, wait_until

# From "Configuration and secrets" in docs/spec.md, less the two only the front end reads.
REQUIRED = """
    APP_HOST API_HOST MAIL_FROM SUPPORT_EMAIL ADMIN_EMAIL POSTMARK_API_TOKEN
    STRIPE_SECRET_KEY STRIPE_WEBHOOK_SECRET R2_ACCOUNT_ID R2_ACCESS_KEY_ID
    R2_SECRET_ACCESS_KEY R2_BUCKET R2_PUBLIC_BUCKET R2_PUBLIC_BASE_URL SENTRY_DSN_API
    FINGERPRINT_REPO FINGERPRINT_REPO_TOKEN DATABASE_URL SEAL_KEY CSRF_SECRET
    RELEASE_COMMIT
""".split()
WEB_ONLY = ["SENTRY_DSN_WEB", "API_INTERNAL_URL"]
PROCESSES = {
    "api": ("uvicorn", "app.main:app", "--port", str(port(3))),
    "worker": ("app.worker",),
}


def production() -> dict[str, str]:
    """Every setting an API process needs, as production has them: APP_ENV is not set."""
    env = {name: value for name, value in os.environ.items() if name not in WEB_ONLY}
    del env["APP_ENV"]
    del env["LOCAL_SERVICES_URL"]
    return env


def refusal(process: str, env: dict[str, str]) -> tuple[int, str]:
    """How the process ends. One that starts anyway is stopped, and reads as code 0."""
    try:
        done = subprocess.run(
            [sys.executable, "-m", *PROCESSES[process]],
            cwd=API,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired as expired:
        return 0, str(expired.output)
    return done.returncode, done.stdout + done.stderr


@pytest.mark.parametrize("process", PROCESSES)
@pytest.mark.parametrize("change", ["missing", "empty"])
def test_each_required_setting_is_needed(process: str, change: str) -> None:
    def start_without(name: str) -> tuple[int, str]:
        env = production()
        if change == "missing":
            del env[name]
        else:
            env[name] = ""
        return refusal(process, env)

    with ThreadPoolExecutor(6) as pool:
        results = dict(zip(REQUIRED, pool.map(start_without, REQUIRED), strict=True))

    for name, (code, output) in results.items():
        assert code != 0, f"{process} started with {name} {change}"
        assert re.search(rf"\b{name}\b", output), f"{process} did not name {name}"
        for other in REQUIRED:
            value = os.environ[other]
            assert value not in output, f"the value of {other} was printed"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("SEAL_KEY", "not-a-fernet-key"),
        ("CSRF_SECRET", "too-short"),
        ("DATABASE_URL", "mysql://made-up"),
        ("LOCAL_SERVICES_URL", "http://127.0.0.1:1/made-up"),
        ("APP_ENV", "staging-made-up"),
    ],
)
def test_a_wrong_value_is_refused_and_not_printed(name: str, value: str) -> None:
    code, output = refusal("api", {**production(), name: value})
    assert code != 0
    assert name in output
    assert value not in output


def test_api_starts_in_production_with_every_required_setting() -> None:
    with running(*PROCESSES["api"], env={"APP_ENV": None, "LOCAL_SERVICES_URL": None}):
        wait_until(lambda: status(f"http://127.0.0.1:{port(3)}/healthz") == 200)


def test_env_example_names_every_setting_with_no_value() -> None:
    lines = (ROOT / ".env.example").read_text().splitlines()
    named = [line for line in lines if line and not line.startswith("#")]
    assert all(line.endswith("=") for line in named)
    assert {line.rstrip("=") for line in named} == {*REQUIRED, *WEB_ONLY, "APP_ENV"}
