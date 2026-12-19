# STR-0: Production baseline
Requirements: REQ-16
Visible: yes
Product: no
Files: .github/dependabot.yml, .gitignore, .env.example, README.md, compose.yaml, bin/**, checks/**, api/**, web/**, tests/vectors/**, tools/verifier/**, docs/deploy.md
## What
The frame every story builds on: two apps, one start page at `/` and one endpoint, `GET /api/me`. No product feature. It delivers `## Baseline for Story 0` in `docs/spec.md`, copied here in short; the spec has the detail. The page shows the Lotline name on the colours of the [browse screen](../docs/mockup.html#v-browse) and, with a session, the caller's display name.

**Repository and CI**
- One repository with protected `main`, `release` and `batch/*`. Every job of the kit's workflows is required: `checks/test`, `checks/lint`, `checks/types`, the secret scan and the test lock. The kit's git hooks are installed by `bin/setup`.
- `bin/setup` installs what is missing, starts PostgreSQL 19 from `compose.yaml` and migrates. `bin/setup --tools` stops after the dependencies. Both are safe to run twice.
- `checks/test`: the migration round trip on a fresh database, pytest, `node --test` and Playwright in headless Chromium. This is also the full regression for batch QA. It reads `Full tests on:` in `docs/spec.md` on every run and follows the spec's skip rule.
- `checks/lint`: Ruff, ESLint, pip-audit, npm audit and `bin/rules`, with every check both rules files list.
- `checks/types`: mypy strict, `tsc --noEmit` and the API contract check.
- All three load `checks/env.sh`, which holds made-up settings. The app and `checks/test` use ports from `$POD_PORT` and database `$POD_DATABASE` when set, and the database is reset on each run.
- `.github/dependabot.yml` covers `uv` in `api/` and `npm` in `web/`, weekly.

**The two apps**
- `web/` is Next.js 16.5 on Node.js 26 and `api/` is FastAPI on Python 3.14 with uv, laid out as `### Code structure` in the spec. The browser engine is set once, by `PLAYWRIGHT_BROWSER` in `web/playwright.config.ts`.
- `proxy.ts` passes `/api` to the API and sets the Content Security Policy with a nonce, HSTS, `nosniff` and a referrer policy.
- Settings load in `api/app/settings.py`, `web/lib/env.ts` and `web/lib/public-env.ts`. Production refuses to start when a required one is missing or empty, or `SEAL_KEY` is not a Fernet key. `.env.example` names each setting with no value.
- Health: `/healthz` on both apps (the API's checks the database), `/healthz/worker` on the API, `/version` on both. The worker writes a heartbeat every 10 seconds, and one over 30 seconds old is reported to Sentry.
- Sentry starts in the API, the worker, the front end's server and the browser, with the spec's collection settings. Logs are JSON lines with a request ID and user ID, and no other personal data.

**Data**
- The first `app` revision makes `users`, `sessions`, `worker_heartbeats` and `ops_runs`, with a working downgrade. Procrastinate's revisions are on their own branch, pinned by `api/alembic/procrastinate-head.txt`.
- `uv run python -m app.seed --name "<display name>"` creates the first admin from `ADMIN_EMAIL`, with a confirmed email and no password. Running it twice changes nothing.

**Worked example builders copy**
- `GET /api/me`: a router, its schemas, one function in `app/accounts/`, the generated client, the page that shows it, and its pytest, Node and Playwright tests. It uses the real `current_user`. Two accounts each get only their own name.

**Local only, refused in production**
- `bin/dev` starts everything. `bin/sample-data` loads the files in `api/app/seed/`, here two sample accounts.
- `bin/sent-mail` prints the messages sent locally. `api/local/` is a small stand-in process for outside services: here Postmark, and later stories add one file each for R2, Stripe and GitHub. This lets the app run with no real keys.

**Release and documents**
- `bin/backup` dumps the database to the private bucket and waits for it. `bin/deployed-commit` prints the commit and fails if the two apps differ. `bin/live-check` checks the three health addresses and passes when no auction has closed.
- `docs/deploy.md`: each setting and which process needs it, first deploy, later deploys, migration commands, backup, restore, rollback, Procrastinate upgrades, and the founder's three setup steps (R2 CORS, Stripe webhook, Sentry alert).
- `README.md`: purpose, audience, fresh-clone setup (requirements, environment names but never values, sample data, start), checks, `PLAYWRIGHT_BROWSER`, deployment (host: none yet; release; rollback) and links to the runbooks.
## Out of scope
Sign-in, every product screen and table beyond those named, deploy settings and previews (there is no host), automatic backups and the restore test (STR-52).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Follow `README.md` on a fresh clone | works | Setup, sample data, start and all three checks succeed |
| Run `bin/setup`, the seed and `bin/sample-data` twice | edge | The second run changes nothing and exits 0 |
| Open `/` at 1280 and 390 | works | The page shows Lotline with no sideways scroll and no console error |
| Two accounts each call `GET /api/me` | works | Each gets only its own display name |
| Call `GET /api/me` with no session, or an expired one | fails properly | 401 with a stable code and no data |
| Open a pull request that fails one check | fails properly | GitHub blocks the merge |
| Commit a made-up secret | fails properly | The hook refuses it, and the CI secret scan fails |
| Start the API, worker and front end with each required setting missing in turn | fails properly | Each process that needs it refuses to start and names the setting, never a value |
| Run `bin/sample-data`, `bin/sent-mail` or `api/local/` with production settings | fails properly | Each refuses |
| Stop the database, then call `/healthz` on the API | fails properly | It fails, and answers 200 once the database is back |
| Stop the worker for over 30 seconds | fails properly | `/healthz/worker` fails and one Sentry event is raised |
| Raise an error in each app on a request with a password, cookie, maximum and link token | edge | None of them is in the Sentry event or the logs |
| Add a route with no access check | fails properly | The route test fails |
| Break each rule `bin/rules` enforces, in a temporary file | fails properly | It fails and names the rule |
| Upgrade, downgrade, upgrade on a fresh database | works | `alembic current --check-heads` passes |
| Change an endpoint without regenerating the client | fails properly | `checks/types` fails |
| `Full tests on: this computer` with `GITHUB_ACTIONS=true` | edge | Playwright is skipped and the spec's line is printed |
| `/version` on both apps, and `bin/deployed-commit` when they differ | edge | Both show `RELEASE_COMMIT`; the script fails on a difference |
## Notes
Needs none.
There is no GitHub repository yet: the orchestrator follows `guides/github.md` first.
Local mode is an explicit setting, `APP_ENV=local`. Unset means production, so forgetting it can never loosen anything.
`.github/workflows/pod.yml` and the hooks are kit files: use them, do not change them.
