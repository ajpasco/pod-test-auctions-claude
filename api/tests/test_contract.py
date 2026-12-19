"""`checks/types` fails when an endpoint changes and the client is not made again."""

import os
from pathlib import Path

import pytest

from tests.support.repository import copy_repository
from tests.support.servers import API, ROOT, run


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    copy_repository(tmp_path)
    (tmp_path / "web/node_modules").symlink_to(ROOT / "web/node_modules")
    (tmp_path / "api/.venv").symlink_to(API / ".venv")
    return tmp_path


def check(copy: Path) -> tuple[int, str]:
    done = run(str(copy / "bin/generate-client"), "--check", env=dict(os.environ))
    return done.returncode, done.stdout + done.stderr


def test_the_committed_client_is_current(copy: Path) -> None:
    code, output = check(copy)
    assert code == 0, output


def test_a_changed_endpoint_is_found(copy: Path) -> None:
    schema = copy / "api/app/schemas/me.py"
    schema.write_text(
        schema.read_text().replace("display_name: str", "display_name: str | None")
    )
    code, output = check(copy)
    assert code != 0
    assert "bin/generate-client" in output


def test_a_client_edited_by_hand_is_found(copy: Path) -> None:
    client = copy / "web/lib/api/generated/types.gen.ts"
    client.write_text(client.read_text() + "\nexport type Extra = string\n")
    assert check(copy)[0] != 0


def test_checks_types_runs_the_contract_check() -> None:
    assert "bin/generate-client --check" in (ROOT / "checks/types").read_text()
