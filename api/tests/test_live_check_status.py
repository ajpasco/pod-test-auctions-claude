"""STR-87: bin/live-check counts a /healthz as healthy only when it answers exactly 200 (REQ-16 AC9).

test_scripts.py already checks that all 200s pass and that a 503 fails and is named.
"""

from collections.abc import Iterator

import pytest

from tests.support.servers import Recorder, run
from tests.test_scripts import hosts


@pytest.fixture
def web() -> Iterator[Recorder]:
    with Recorder() as server:
        yield server


@pytest.mark.parametrize("answer", [204, 302])
@pytest.mark.parametrize(
    ("app", "path"),
    [("api", "/healthz"), ("api", "/healthz/worker"), ("web", "/healthz")],
)
def test_any_answer_but_200_is_not_healthy(
    answer: int, app: str, path: str, recorder: Recorder, web: Recorder
) -> None:
    server = recorder if app == "api" else web
    server.answers[path] = (answer, "")
    done = run("bin/live-check", env=hosts(recorder, web))
    assert done.returncode != 0
    assert f"Not healthy: http://{server.address}{path}" in done.stderr
    # It stops before verifying any auction's log.
    assert not any(asked.startswith("/api/lots") for _, asked, _ in recorder.requests)
