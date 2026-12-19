"""The models and the migrations describe the same tables. `checks/test` runs the round trip."""

import os

from tests.support.servers import run


def test_models_match_the_migrations() -> None:
    done = run(
        "uv", "run", "--directory", "api", "alembic", "check", env=dict(os.environ)
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_every_branch_is_at_its_newest_revision() -> None:
    done = run(
        *("uv", "run", "--directory", "api", "alembic", "current", "--check-heads"),
        env=dict(os.environ),
    )
    assert done.returncode == 0, done.stdout + done.stderr
