# Rules: FastAPI

For everything under `api/`: the API, the worker and their PostgreSQL database. Based on FastAPI's Bigger Applications layout and the PRD. Numbers in square brackets are the sources in `docs/spec.md`. A reviewer checks each rule against the diff.

## Layers and folders

1. `app/main.py` creates the app, includes the routers and starts and stops shared resources in its lifespan. Nothing else [16].
2. Endpoints live in `app/routers/`, one module for each resource, under the `/api` path. An endpoint takes a model from `app/schemas/`, calls functions in an area package and returns a `schemas` model [16].
3. `app/routers/` and `app/schemas/` never import `sqlalchemy` or `app.db`. A router gets its database session from `app/dependencies.py` and passes it on.
4. Auction rules live only in `app/auctions/`. Building, sealing and revealing log entries live only in `app/log/` (REQ-3, REQ-10).
5. Every write to `bids`, `auctions` or `log_entries` happens in `app/auctions/`, in one transaction that holds the auction's row lock (REQ-3, REQ-4). Nothing in `app/admin/` or `app/routers/admin*.py` writes a bid (REQ-11 AC2).
6. `app/db/` holds models, the engine and the session only.
7. Every Procrastinate task is declared in `app/tasks.py`, takes row IDs, calls one function in an area package and gives the same result when run twice (REQ-7 AC3).
8. Work that must survive a restart is a row written in the transaction that causes it. The task is deferred after the commit, and a periodic task defers rows still waiting [27] (REQ-17 AC2).
9. Postmark is called only in `app/notify/`, Stripe only in `app/payments/`, R2 only in `app/storage.py` and GitHub only in `app/log/`.

## Naming

10. Modules and tables are `snake_case`, and tables are plural. Router modules are named for their resource (`bids.py`). Request models end `In` and response models end `Out`.
11. Money columns end `_cents`. Time columns end `_at`.
12. Each area package raises its own named exceptions from its `errors.py`.

## Data

13. Money is whole cents in `BigInteger` columns. No `Float` or `Numeric` money columns (REQ-8 AC3).
14. Time columns are `DateTime(timezone=True)`. Auction time checks use the database clock (`auctions.clock.db_now`), never `datetime.now()` (REQ-4 AC2).
15. Database access uses the async session, one for each request or task. No lazy loading: load related rows in the query [23].
16. The schema changes only through new Alembic revisions with a working downgrade (REQ-16 AC7). Never edit a revision already merged to `main`. Drop a column or table only in a release after the code stops using it (REQ-16 AC8).
17. No code updates or deletes rows in `log_entries` or `admin_actions` (REQ-10 AC1, REQ-11 AC3).
18. A change to Procrastinate's version comes in its own pull request, with its `pre` migrations before the deploy and its `post` migrations after [28].

## Access and settings

19. Every endpoint that reads or changes a user's data depends on `current_user` and filters by it, or sits on the admin router, which depends on `require_admin` (REQ-16 AC1).
20. Every endpoint that changes data depends on `csrf_check`. The Stripe webhook is the one exception, and it verifies Stripe's signature on the raw body [13][37].
21. Read environment variables only in `app/settings.py` [17].
22. Send email only by inserting a notification row (REQ-7 AC3).
23. Logs and Sentry events hold user IDs only: no email, display name, token, password or maximum (REQ-16 AC9).

## Async

24. No blocking calls in async endpoints. Image work, `pg_dump`, Postmark and GitHub calls run in tasks.

## Errors

25. Catch named exceptions only. `main.py` turns each area exception into one error response with a stable `code` and the PRD's message. `app/worker.py` alone may catch `Exception`, to report it to Sentry and keep the closer loop running.
26. A bid, payment or email is never reported as done before its transaction commits (REQ-12 AC2).

## Tests

27. Tests live in `api/tests/`, in folders named like the `app/` packages. They use `pytest.mark.anyio` and HTTPX's `AsyncClient` against a real PostgreSQL [20]. Task tests use Procrastinate's in-memory connector and run each task twice [29].

Reviewers check rules 1, 2, 4, 5, 7 to 12, 14, 15, 18 to 20, 22 to 24, 26 and 27, and that no merged revision is edited (rule 16).

## Enforced by CI

- Ruff, `uv run ruff check`, with its default rules plus the `S` (security), `B` (bugbear), `ASYNC`, `DTZ` and `BLE` (blind except) rule sets in `api/pyproject.toml`, and `uv run ruff format --check` (rules 14, 24, 25).
- mypy in strict mode, `uv run mypy --strict app`.
- pip-audit, `uv run pip-audit`, failing on any package with a known vulnerability (REQ-16 AC3).
- An Alembic round trip: upgrade, downgrade and upgrade on a fresh database, then `alembic current --check-heads` [24] (rule 16).
- The contract check in `checks/types`: `api/openapi.json` must match the app's current schema.
- `bin/rules`, which lists files with `git ls-files --cached --others --exclude-standard` and fails when:
  - `sqlalchemy` or `app.db` is imported in `app/routers/` or `app/schemas/` (rule 3);
  - `app.auctions.bidding` is imported in `app/admin/` or `app/routers/admin*.py` (rule 5);
  - a file in `app/db/` imports another `app` package (rule 6);
  - `@app.task` or `@app.periodic` appears outside `app/tasks.py` (rule 7);
  - `postmark` appears outside `app/notify/`, `stripe` is imported outside `app/payments/`, or `boto3` outside `app/storage.py` (rule 9);
  - a model or migration declares a `Float` or `Numeric` column ending `_cents` (rule 13);
  - `datetime.now(` or `datetime.utcnow(` appears in `app/auctions/` (rule 14);
  - a revision in `alembic/versions/` has no `downgrade`, or one whose body is only `pass` (rule 16);
  - `UPDATE log_entries`, `DELETE FROM log_entries`, `UPDATE admin_actions` or `DELETE FROM admin_actions` appears, or `.delete(` or `update(` is called on `LogEntry` or `AdminAction` (rule 17);
  - `os.environ` or `os.getenv` appears outside `app/settings.py` (rule 21);
  - `noqa: BLE001` appears outside `app/worker.py` (rule 25).
- A database trigger refuses UPDATE and DELETE on `log_entries` and `admin_actions`, and a test checks it (rule 17).
