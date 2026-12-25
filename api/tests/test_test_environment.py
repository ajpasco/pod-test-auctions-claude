"""The tests run the app as production does, whoever starts them (BUG-242).

A coding agent's session sets variables that some packages answer by printing a hint to stderr,
which breaks the tests that read a server's log as JSON lines.
"""

import os
import subprocess
import sys

import pytest

from tests.support.servers import API

AGENT_VARIABLES = ["CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION"]


@pytest.mark.parametrize("name", AGENT_VARIABLES)
def test_no_agent_session_variable_reaches_the_tests(name: str) -> None:
    assert name not in os.environ


def test_a_server_the_tests_start_prints_nothing_on_importing_stripe() -> None:
    started = subprocess.run(
        [sys.executable, "-c", "import stripe"],
        cwd=API,
        env=os.environ,
        capture_output=True,
        check=True,
    )
    assert started.stdout == b""
    assert started.stderr == b""
