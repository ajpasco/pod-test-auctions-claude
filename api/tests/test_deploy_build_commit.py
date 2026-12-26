"""After the backup, later deploys build and migrate from the new commit (BUG-267, review finding 1).

The guide starts `./release merge` from the deployed (old) commit so the backup matches the
database. Left there, step 1 rebuilds the old code and step 2's `alembic upgrade app@head`
upgrades to the old head, so the new release would start without its columns. The guide must
move the checkout to the merged release after `./release merge` and before the migrations.
"""

from tests.test_deploy_backup_order import (
    CHECKOUT,
    MIGRATE,
    RELEASE,
    first_line_with,
    later_deploys,
)

BACK_TO_NEW = "git checkout --detach origin/release"


def test_the_checkout_moves_to_the_new_commit_between_the_backup_and_the_migrations() -> (
    None
):
    lines = later_deploys()
    release = first_line_with(lines, RELEASE)
    back = first_line_with(lines, BACK_TO_NEW)
    assert release < back < first_line_with(lines, MIGRATE)


def test_no_other_checkout_follows_the_move_to_the_new_commit() -> None:
    lines = later_deploys()
    back = first_line_with(lines, BACK_TO_NEW)
    later = [line for line in lines[back + 1 :] if "git checkout" in line]
    assert later == [], f"the build must stay on the new commit: {later}"
    assert first_line_with(lines, CHECKOUT) < back
