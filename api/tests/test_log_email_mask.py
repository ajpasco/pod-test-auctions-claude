"""STR-87: the API's log lines replace text shaped like an email address with "[email]"
(REQ-16 AC9, D-20g)."""

import json
import logging
from pathlib import Path

from app.observability import _JsonLines
from tests.support.servers import port, running, status, wait_until

ADDRESS = "qa16@example.com"


def test_a_request_line_masks_an_email_in_its_path(tmp_path: Path) -> None:
    log = tmp_path / "api.log"
    base = f"http://127.0.0.1:{port(3)}"
    with running("uvicorn", "app.main:app", "--port", str(port(3)), log=log):
        # Nothing answers until the server is up; then this address is a 404.
        wait_until(lambda: status(f"{base}/{ADDRESS}") == 404)
        assert status(f"{base}/lots/{ADDRESS}?token=lt-3f9c1e") == 404
    written = log.read_text()
    assert ADDRESS not in written
    assert "lt-3f9c1e" not in written
    paths = [json.loads(line).get("path") for line in written.splitlines()]
    assert "/[email]" in paths
    assert "/lots/[email]" in paths


def test_a_message_masks_an_email() -> None:
    record = logging.LogRecord(
        "app.notify",
        logging.ERROR,
        __file__,
        1,
        "Delivery to %s failed",
        (ADDRESS,),
        None,
    )
    entry = json.loads(_JsonLines().format(record))
    assert entry["message"] == "Delivery to [email] failed"


def test_an_error_masks_an_email() -> None:
    try:
        raise ValueError(f"No account for {ADDRESS}")
    except ValueError as error:
        record = logging.LogRecord(
            "app", logging.ERROR, __file__, 1, "failed", (), (ValueError, error, None)
        )
    line = _JsonLines().format(record)
    assert ADDRESS not in line
    assert "No account for [email]" in json.loads(line)["error"]
