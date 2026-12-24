# Rules: FastAPI

For everything under `api/`: the API, the worker and their PostgreSQL database. Based on FastAPI's Bigger Applications layout, the PRD and the founder's `idea/tech-spec.md`, cited here as "tech spec". Numbers in square brackets are the sources in `docs/spec.md`. A reviewer checks each rule against the diff.

## Layers and folders

1. `app/main.py` creates the app, includes the routers, registers the error handlers of rule 25 and starts and stops shared resources in its lifespan. Nothing else [16][59].
2. Endpoints live in `app/routers/`, one module for each resource, under the `/api` path. Four paths sit outside `/api`, because a health checker, `bin/deployed-commit` and the browser's live connection call them on `API_HOST` directly: `/healthz`, `/healthz/worker`, `/version` and `/ws` (REQ-16 AC9, REQ-5). An endpoint takes a model from `app/schemas/`, calls functions in an area package and returns a `schemas` model [16].
3. `app/routers/` and `app/schemas/` never import `sqlalchemy` or `app.db`. A router gets its database session from `app/dependencies.py` and passes it on (tech spec, rule 1) [16].
4. Auction rules live only in `app/auctions/`. Building, sealing and revealing log entries live only in `app/log/` (REQ-3, REQ-10). Every fingerprint is worked out by `log.fingerprints.fingerprint(previous, body)`, and no other code hashes one. The app's log entries pass the body `{lot, seq, kind, data}`. The sample reader under `api/tests/` calls the same function with the sample's own body (REQ-19).
5. Every write to `bids`, `auctions` or `log_entries` happens in one of five functions in `app/auctions/`: `scheduling.schedule`, `opening.open`, `bidding.place`, `closing.close` and `cancelling.cancel`. Each runs in one transaction that holds the auction's row lock (REQ-3, REQ-4, REQ-10 AC1; tech spec, rule 3). Nothing in `app/admin/` or `app/routers/admin*.py` writes a bid (REQ-11 AC2).
6. `app/db/` holds models, the engine and the session only (tech spec, rule 4).
7. Every Procrastinate task is declared in `app/tasks.py`, takes row IDs, calls one function in an area package and gives the same result when run twice (REQ-7 AC3; tech spec, rule 5).
8. Work that must survive a restart is a row written in the transaction that causes it. The task is deferred after the commit, and the sweep defers rows still waiting. Timed work is a due check in the sweep, never a schedule of its own, because a periodic task over 10 minutes late is skipped [27] (REQ-17 AC2, REQ-16 AC7).
9. Each outside service is called in one place, where its once-only check lives: Postmark only in `app/notify/` (REQ-7 AC3), Stripe only in `app/payments/` (REQ-8 AC2, AC5), R2 only in `app/storage.py` (REQ-2) and GitHub only in `app/log/` (REQ-10 AC7).

## Naming

10. Modules are `snake_case`, and a router module is named for its resource (`bids.py`), as in [16]. Tables are plural `snake_case`, as in the tech spec's data model. Request models end `In` and response models end `Out`, as in FastAPI's own examples [60].
11. Money columns end `_cents`. Time columns end `_at` (tech spec, rule 6 and its data model).

## Data

12. Money is whole cents in `BigInteger` columns. No `Float` or `Numeric` money columns (REQ-8 AC3).
13. Time columns are `DateTime(timezone=True)`. Auction time checks use the database clock (`auctions.clock.db_now`), never `datetime.now()` (REQ-4 AC2).
14. Database access uses the async session, one for each request or task. No lazy loading: load related rows in the query [23].
15. The app's schema changes only through new Alembic revisions in `alembic/versions/`, on the branch labelled `app`, each with a working downgrade (REQ-16 AC7). Never edit a revision already merged to `main`. Drop a column or table only in a release after the code stops using it (REQ-16 AC8).
16. No code updates or deletes rows in `log_entries` or `admin_actions` (REQ-10 AC1, REQ-11 AC3).
17. A change to Procrastinate's version comes in its own pull request and its own release. That pull request updates `alembic/procrastinate-head.txt`. Its migrations cannot be downgraded [45], so the release runs `bin/backup` first, then the `pre` revisions, the deploy and the `post` revisions [28].
18. No Alembic command uses the bare target `head`: there are two branches, and it fails [44]. Use `heads`, `app@head` or a named Procrastinate revision.

## Access and settings

19. Each router module makes `router = APIRouter(dependencies=[Depends(current_user)])` for private data, and its endpoints filter by that user. Admin modules depend on `require_admin` instead (REQ-16 AC1) [16]. An endpoint with no signed-in user goes on a second router named `public`, and returns only what the PRD's privacy table gives everyone. The public endpoints are: browse and search, a lot, a bid log, a receipt lookup, a profile, sign-up with an invite and checking its link, sign-in, asking for and completing a password reset and checking its link, confirming an email, the Stripe webhook and the four paths in rule 2.
20. Every endpoint that changes data depends on `csrf_check`, which checks the `Origin` of every call and the session's token of a signed-in one. The Stripe webhook is the one exception, and it verifies Stripe's signature on the raw body [13][37].
21. Read environment variables only in `app/settings.py` [17].
22. Send email only by inserting a notification row (REQ-7 AC3). Rows are inserted only in `app/notify/`, by `queue.add` and the sweep in `due`. Each issues `NOTIFY user_notices` with the user's ID in the same transaction, so the bell hears of it (REQ-23 AC9). A link token is made in the send task. It is never stored unhashed, logged or passed as a task argument (REQ-1 AC1, AC3, AC4).
23. Logs and Sentry events hold user IDs only: no email, display name, token, password or maximum (REQ-16 AC9). `sentry_sdk.init` is called only in `app/observability.py`, with the `data_collection` settings in `docs/spec.md` [49]. No token, email or other personal value is part of an endpoint's path or query, because Sentry always records the address [49]. So the admin's search for an account sends its term in the request's body.

## Async

24. No blocking calls in async endpoints. Image work, `pg_dump`, Postmark and GitHub calls run in tasks (tech spec, rule 13).

## Errors

25. Each area package defines its exceptions in its `errors.py`, and `main.py` registers one handler for each with `@app.exception_handler` [59]. The handler returns one error response with a stable `code` and the PRD's message. Every 4xx answer of `POST /api/auctions/{id}/bids` except 401 also carries `support_email`, and no answer from any other endpoint does (REQ-18). `refusal` in `main.py` adds it, never an area package or a dependency.
26. Catch named exceptions only. Each handler re-raises, returns a defined error response, or reports to Sentry (tech spec, rule 14). `app/worker.py` alone may catch `Exception`, to report it to Sentry and keep the closer loop running.
27. A bid, payment or email is never reported as done before its transaction commits (REQ-12 AC2).

## Tests

28. Tests live in `api/tests/`, in folders named like the `app/` packages. They use `pytest.mark.anyio` and HTTPX's `AsyncClient` against a real PostgreSQL [20]. Task tests use Procrastinate's in-memory connector and run each task twice [29].
29. Stop only the servers you started, by process id. Never stop programs by name: other worktrees run the same ones.

## Releases

30. A change to an endpoint only adds. No path, method, success status, response field or accepted value is removed, and no request field becomes required, until the release after the front end stops using it (REQ-31). A deliberate break is a line in `api/compat-exceptions.txt`, in the same pull request: the newest `release-*` tag, the method and path, the change and the reason, separated by tabs. It counts only while that tag is the newest. Change what an endpoint does only behind a new field or a new endpoint, and keep the old one for one release.

Reviewers check rules 1, 2, 4, 5, 7 to 11, 13, 14, 17, 20 and 22 to 29. They also check that no merged revision is edited (rule 15), that each new `public` endpoint is on rule 19's list, and each new line of `api/compat-exceptions.txt` and the last sentence of rule 30.

## Enforced by CI

- Ruff, `uv run ruff check`, with its default rules plus the `S` (security), `B` (bugbear), `ASYNC`, `DTZ` and `BLE` (blind except) rule sets in `api/pyproject.toml`, and `uv run ruff format --check` (rules 13, 24, 26).
- mypy in strict mode, `uv run mypy --strict app`.
- pip-audit, `uv run pip-audit`, failing on any package with a known vulnerability (REQ-16 AC3).
- The Alembic round trip in `checks/test`, on a fresh database: `alembic upgrade app@head`, `alembic downgrade base`, `alembic upgrade heads`, then `alembic current --check-heads` [24][44] (rule 15). It leaves out Procrastinate's branch, whose downgrades raise an error [45].
- The contract check in `checks/types`: `api/openapi.json` must match the app's current schema.
- `bin/api-compat` in `checks/types`: `api/openapi.json` must keep what the same file held at the newest `release-*` tag, by version order (`git tag --sort=-v:refname`) [67], apart from the lines of `api/compat-exceptions.txt` that name that tag (rule 30). It fails when the tags cannot be fetched or the tag has no `api/openapi.json`, and passes with a message only when the fetch succeeds and no `release-*` tag exists.
- `bin/rules`, which lists files with `git ls-files --cached --others --exclude-standard` and fails when:
  - `sqlalchemy` or `app.db` is imported in `app/routers/` or `app/schemas/` (rule 3);
  - `app.auctions.bidding` is imported in `app/admin/` or `app/routers/admin*.py`, or `Bid(` or `LogEntry(` is constructed in `api/app/` outside `app/auctions/` and `app/log/` (rule 5);
  - a file in `app/db/` imports another `app` package (rule 6);
  - `@app.task` or `@app.periodic` appears outside `app/tasks.py` (rule 7);
  - in `api/app/`, `postmarkapp.com` or `postmark_api_token` appears outside `app/notify/` and `app/settings.py`, `stripe` is imported outside `app/payments/`, `boto3` is imported outside `app/storage.py`, or `api.github.com` or `fingerprint_repo_token` appears outside `app/log/` and `app/settings.py` (rule 9);
  - a model or migration declares a `Float` or `Numeric` column ending `_cents` (rule 12);
  - `datetime.now(` or `datetime.utcnow(` appears in `app/auctions/` (rule 13);
  - a revision in `alembic/versions/` has no `downgrade`, or one whose body is only `pass` (rule 15);
  - in `api/app/`, `UPDATE log_entries`, `DELETE FROM log_entries`, `UPDATE admin_actions` or `DELETE FROM admin_actions` appears, or `.delete(` or `update(` is called on `LogEntry` or `AdminAction` (rule 16). Tests and migrations are outside this check, because the trigger's test must try those statements;
  - `alembic/procrastinate-head.txt` differs from the newest revision on the `procrastinate` branch of the installed package (rule 17);
  - `alembic upgrade head` or `alembic downgrade head`, with the bare `head`, appears in a script, workflow or `docs/deploy.md` (rule 18);
  - `os.environ` or `os.getenv` appears in `api/app/` outside `app/settings.py` (rule 21);
  - `insert(Notification)` appears, or a `Notification(` row is made, in `api/app/` outside `app/notify/`. The model's own declaration in `app/db/` is set aside (rule 22);
  - `sentry_sdk.init(` appears outside `app/observability.py` (rule 23);
  - `noqa: BLE001` appears outside `app/worker.py` (rule 26).
- A database trigger refuses UPDATE and DELETE on `log_entries` and `admin_actions`, and a test checks it (rule 16).
- A test walks the app's routes and fails when a route has neither `current_user` nor `require_admin` among its dependencies and is not on a `public` router (rule 19).
- A test raises an error on a request that carries a maximum, a password, a cookie and a link token, and fails if any of them is in the Sentry event (rule 23).
