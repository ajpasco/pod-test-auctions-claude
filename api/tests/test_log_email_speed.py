"""BUG-406 (STR-87): masking email-shaped text takes time in line with a path's length, so one
request with a long path cannot hold an API copy (REQ-16 AC9; REQ-16's uptime target)."""

import json
import socket
import time
from pathlib import Path

from tests.support.servers import port, running, status, wait_until

LETTERS = "a" * 100_000
# The longest path uvicorn takes is 65,535 characters; a longer one is a 400 before any line.
PATH_LETTERS = "a" * 65_000


def test_a_request_for_a_long_path_is_logged_at_once(tmp_path: Path) -> None:
    log = tmp_path / "api.log"
    base = f"http://127.0.0.1:{port(4)}"
    with running("uvicorn", "app.main:app", "--port", str(port(4)), log=log):
        # Nothing answers until the server is up; then this address is a 404.
        wait_until(lambda: status(f"{base}/healthz") == 200)
        started = time.monotonic()
        # Real time is what this checks. With the pattern that retries each position, this
        # request took 3.6s here; once each run is tried once, a few hundredths of a second.
        answer = _get(port(4), f"/{PATH_LETTERS}")
        elapsed = time.monotonic() - started
        assert answer.startswith(b"HTTP/1.1 404 ")
        assert elapsed < 1, f"one request took {elapsed:.1f}s"
        # Its line may be written just after the answer is sent; this waits for it.
        wait_until(lambda: f"/{PATH_LETTERS}" in log.read_text())
    paths = [json.loads(line).get("path") for line in log.read_text().splitlines()]
    assert f"/{PATH_LETTERS}" in paths


def test_masking_100000_letters_with_no_at_sign_is_quick() -> None:
    from app.observability import _EMAIL

    started = time.monotonic()
    # Real time is what this checks: minutes with the old pattern, milliseconds with the new.
    assert _EMAIL.sub("[email]", f"/{LETTERS}") == f"/{LETTERS}"
    assert time.monotonic() - started < 1


def _get(to: int, path: str) -> bytes:
    """One GET by hand: httpx refuses an address this long."""
    with socket.create_connection(("127.0.0.1", to), timeout=60) as connection:
        connection.sendall(
            f"GET {path} HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n".encode()
        )
        answer = b""
        while chunk := connection.recv(65536):
            answer += chunk
    return answer


def test_an_email_after_a_long_run_is_still_masked() -> None:
    from app.observability import _EMAIL

    text = f"/{LETTERS}/qa16@example.com"
    assert _EMAIL.sub("[email]", text) == f"/{LETTERS}/[email]"
    assert _EMAIL.sub("[email]", f"/{LETTERS}qa16@example.com") == "/[email]"
