"""Breaks each rule `bin/rules` enforces, in a temporary copy, and checks that it is named."""

import os
from pathlib import Path

import pytest

from tests.support.repository import copy_repository
from tests.support.servers import ROOT, run

REVISION = "api/alembic/versions/9999_made_up.py"

# Each case: the rules file and rule number that must be named, a file, and its broken text.
BROKEN = [
    ("fastapi.md rule 3", "api/app/routers/x.py", "from sqlalchemy import select\n"),
    ("fastapi.md rule 3", "api/app/routers/x.py", "import app.db.models\n"),
    ("fastapi.md rule 3", "api/app/schemas/x.py", "from app.db import models\n"),
    ("fastapi.md rule 3", "api/app/schemas/x.py", "from app import db\n"),
    ("fastapi.md rule 5", "api/app/admin/x.py", "from app.auctions import bidding\n"),
    (
        "fastapi.md rule 5",
        "api/app/routers/admin_x.py",
        "import app.auctions.bidding\n",
    ),
    ("fastapi.md rule 5", "api/app/listings/x.py", "row = Bid(maximum_cents=1)\n"),
    (
        "fastapi.md rule 5",
        "api/app/listings/x.py",
        "row = models.LogEntry(sequence=1)\n",
    ),
    ("fastapi.md rule 6", "api/app/db/x.py", "from app.accounts import sessions\n"),
    ("fastapi.md rule 7", "api/app/accounts/x.py", "@app.task\ndef send(): ...\n"),
    (
        "fastapi.md rule 7",
        "api/app/accounts/x.py",
        "@app.periodic(cron='* * * * *')\ndef s(): ...\n",
    ),
    (
        "fastapi.md rule 9",
        "api/app/accounts/x.py",
        "URL = 'https://api.postmarkapp.com'\n",
    ),
    ("fastapi.md rule 9", "api/app/accounts/x.py", "x = settings.postmark_api_token\n"),
    ("fastapi.md rule 9", "api/app/accounts/x.py", "import stripe\n"),
    ("fastapi.md rule 9", "api/app/ops/x.py", "import boto3\n"),
    ("fastapi.md rule 9", "api/app/ops/x.py", "URL = 'https://api.github.com'\n"),
    ("fastapi.md rule 9", "api/app/ops/x.py", "x = settings.fingerprint_repo_token\n"),
    ("fastapi.md rule 12", "api/app/db/x.py", "price_cents = mapped_column(Numeric)\n"),
    (
        "fastapi.md rule 12",
        "api/app/db/x.py",
        "fee_cents: Mapped[float] = mapped_column(\n    Float)\n",
    ),
    (
        "fastapi.md rule 12",
        REVISION,
        "def downgrade():\n    op.drop_table('x')\n\nsa.Column('fee_cents', sa.Numeric(10, 2))\n",
    ),
    ("fastapi.md rule 13", "api/app/auctions/x.py", "now = datetime.now(UTC)\n"),
    ("fastapi.md rule 13", "api/app/auctions/x.py", "now = datetime.utcnow()\n"),
    ("fastapi.md rule 15", REVISION, "def upgrade():\n    op.drop_table('x')\n"),
    (
        "fastapi.md rule 15",
        REVISION,
        "def downgrade() -> None:\n    '''Nothing.'''\n    pass\n",
    ),
    (
        "fastapi.md rule 16",
        "api/app/log/x.py",
        "SQL = 'update log_entries set data = 1'\n",
    ),
    ("fastapi.md rule 16", "api/app/admin/x.py", "SQL = 'DELETE FROM admin_actions'\n"),
    (
        "fastapi.md rule 16",
        "api/app/log/x.py",
        "query = update(LogEntry).values(data={})\n",
    ),
    (
        "fastapi.md rule 16",
        "api/app/admin/x.py",
        "session.query(AdminAction).delete()\n",
    ),
    (
        "fastapi.md rule 17",
        "api/alembic/procrastinate-head.txt",
        "procrastinate_0001\n",
    ),
    ("fastapi.md rule 18", "docs/deploy.md", "Run `alembic upgrade head`.\n"),
    ("fastapi.md rule 18", "bin/x", "uv run alembic downgrade head\n"),
    ("fastapi.md rule 18", ".github/workflows/x.yml", "run: alembic upgrade head\n"),
    ("fastapi.md rule 21", "api/app/accounts/x.py", "x = os.environ['A']\n"),
    ("fastapi.md rule 21", "api/app/accounts/x.py", "x = os.getenv('A')\n"),
    ("fastapi.md rule 23", "api/app/worker.py", "sentry_sdk.init(dsn='')\n"),
    (
        "fastapi.md rule 26",
        "api/app/accounts/x.py",
        "except Exception:  # noqa: BLE001\n",
    ),
    ("nextjs.md rule 1", "web/app/(public)/helper.ts", "export const x = 1\n"),
    ("nextjs.md rule 3", "web/app/(public)/page.tsx", "await fetch('/api/me')\n"),
    ("nextjs.md rule 3", "web/lib/x.ts", "await fetch('/api/me')\n"),
    (
        "nextjs.md rule 5",
        "web/components/x/x.tsx",
        "new WebSocket('wss://example.com')\n",
    ),
    ("nextjs.md rule 7", "web/lib/verify/x.ts", "import { money } from '../format'\n"),
    ("nextjs.md rule 7", "web/lib/verify/x.ts", "import { hash } from 'node:crypto'\n"),
    ("nextjs.md rule 8", "web/lib/x.ts", "'use server'\n"),
    ("nextjs.md rule 9", "web/lib/x.ts", '"use cache"\n'),
    ("nextjs.md rule 9", "web/lib/x.ts", "unstable_cache(read)\n"),
    ("nextjs.md rule 9", "web/app/(public)/page.tsx", "export const revalidate = 60\n"),
    ("nextjs.md rule 11", "web/components/LotCard/lot-card.tsx", "export {}\n"),
    ("nextjs.md rule 11", "web/lib/myThing.ts", "export {}\n"),
    ("nextjs.md rule 11", "web/app/(account)/Sign_In/page.tsx", "export {}\n"),
    ("nextjs.md rule 11", "web/components/x/x.css", "a { color: inherit }\n"),
    ("nextjs.md rule 12", "web/components/x/x.tsx", "new Intl.NumberFormat('en-US')\n"),
    (
        "nextjs.md rule 12",
        "web/components/x/x.tsx",
        "new Intl.DateTimeFormat('en-US')\n",
    ),
    ("nextjs.md rule 12", "web/components/x/x.tsx", "value.toLocaleString()\n"),
    ("nextjs.md rule 12", "web/lib/x.ts", "value.toFixed(2)\n"),
    ("nextjs.md rule 13", "web/components/x/x.module.css", "a { color: #fff }\n"),
    (
        "nextjs.md rule 13",
        "web/components/x/x.tsx",
        "const style = { color: 'rgb(0 0 0)' }\n",
    ),
    (
        "nextjs.md rule 13",
        "web/components/x/x.module.css",
        "a { color: hsl(0 0% 0%) }\n",
    ),
    (
        "nextjs.md rule 13",
        "web/components/x/x.module.css",
        "a { font-family: Arial }\n",
    ),
    ("nextjs.md rule 13", "web/components/x/x.module.css", "a { font-size: 14px }\n"),
    (
        "nextjs.md rule 13",
        "web/components/x/x.module.css",
        "a { border-radius: 4px }\n",
    ),
    ("nextjs.md rule 13", "web/styles/x.css", "a { box-shadow: 0 1px 2px black }\n"),
    ("nextjs.md rule 14", "web/lib/x.ts", "const x = process.env.APP_HOST\n"),
    ("nextjs.md rule 14", "web/proxy.ts", "const x = process.env.APP_HOST\n"),
    (
        "nextjs.md rule 14",
        "web/next.config.ts",
        "const x = process.env.NEXT_PUBLIC_HOST\n",
    ),
    ("nextjs.md rule 14", "web/lib/env.ts", "export const x = process.env.APP_HOST\n"),
    ("nextjs.md rule 14", "web/lib/x.ts", "document.documentElement.dataset.apiHost\n"),
    ("nextjs.md rule 15", "web/components/x/x.tsx", "import Image from 'next/image'\n"),
    ("nextjs.md rule 17", "web/lib/x.ts", "Sentry.init({})\n"),
]


@pytest.fixture(scope="module")
def copy(tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("repository")
    copy_repository(target)
    return target


def rules(root: Path) -> tuple[int, str]:
    done = run("bin/rules", str(root), env=dict(os.environ))
    return done.returncode, done.stdout + done.stderr


def test_the_repository_follows_the_rules() -> None:
    code, output = rules(ROOT)
    assert code == 0, output


def test_the_copy_follows_the_rules(copy: Path) -> None:
    code, output = rules(copy)
    assert code == 0, output


@pytest.mark.parametrize(
    ("rule", "name", "text"),
    BROKEN,
    ids=[f"{rule}-{index}" for index, (rule, *_) in enumerate(BROKEN)],
)
def test_a_broken_rule_is_named(rule: str, name: str, text: str, copy: Path) -> None:
    path = copy / name
    before = path.read_bytes() if path.exists() else None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    try:
        code, output = rules(copy)
    finally:
        if before is None:
            path.unlink()
        else:
            path.write_bytes(before)
    assert code != 0
    assert f"rules/{rule}: {name}" in output


def test_checks_lint_runs_the_rules() -> None:
    assert "bin/rules" in (ROOT / "checks/lint").read_text()
