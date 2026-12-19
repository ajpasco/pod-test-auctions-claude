# BUG-8: Production start commands install the development tools

Severity: medium
Category: prd

Found by: .pod/reports/STR-0-review-20261219T180904Z.md, finding 3

- `docs/deploy.md` builds with `uv sync --locked --no-dev`, but starts the API and worker with plain `uv run`, which syncs again and adds pytest, mypy, Ruff and pip-audit.
- A start then needs the package index and a writable folder, and can fail without them.

Fix: add `--no-dev` to the commands at lines 10-11, 156-159, 171 and 173.

From .pod/reports/foundation-batch-review-20261219T211628Z.md: fix this before the first deploy. On a host that cannot reach the package index at start, it becomes a broken deploy, and high.
