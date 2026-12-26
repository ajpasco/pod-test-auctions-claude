"""Later deploys back up with the code that matches the database (BUG-267).

`./release merge` runs `bin/backup` from the checkout it starts in, before the migrations.
Started from the new commit, the backup's code can read a column the database does not have
yet, and the release stops. The guide must start it from the deployed commit, and keep the
backup before the migrations.
"""

from tests.support.servers import ROOT

CHECKOUT = 'git checkout --detach "$(bin/deployed-commit)"'
RELEASE = "./release merge"
MIGRATE = "alembic upgrade app@head"


def later_deploys() -> list[str]:
    text = (ROOT / "docs/deploy.md").read_text()
    section = text.split("\n## Later deploys\n", 1)[1].split("\n## ", 1)[0]
    return [line.strip() for line in section.splitlines()]


def first_line_with(lines: list[str], needle: str) -> int:
    found = [n for n, line in enumerate(lines) if needle in line]
    assert found, f"Later deploys has no line with {needle!r}"
    return found[0]


def test_release_merge_runs_from_the_deployed_commit() -> None:
    lines = later_deploys()
    checkout = first_line_with(lines, CHECKOUT)
    assert RELEASE in lines[checkout + 1 :], "./release merge must follow the checkout"


def test_the_backup_still_comes_before_the_migrations() -> None:
    lines = later_deploys()
    assert first_line_with(lines, RELEASE) < first_line_with(lines, MIGRATE)
