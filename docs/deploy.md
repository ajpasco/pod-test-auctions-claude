# Deploy runbook

No host is chosen. These steps fit any host that runs long-lived processes. `docs/spec.md`, under "Where it runs", lists what the host must provide.

Lotline is three processes from one commit, sharing one PostgreSQL 19 database:

| Process | Folder | Start command | Health check |
| --- | --- | --- | --- |
| Front end | `web/` | `npm run start -- --port <port>` | `GET /healthz` |
| API | `api/` | `uv run fastapi run app/main.py --port <port>` | `GET /healthz` (also checks the database) |
| Worker | `api/` | `uv run python -m app.worker` | `GET /healthz/worker` on the API |

Run one process in each copy of the API. The front end is public at `APP_HOST` and the API at `API_HOST`, both over HTTPS. The front end passes `/api` calls to the API at `API_INTERNAL_URL`.

Run the worker on its own computer, or with its own share of the processor that no API copy uses, such as a CPU limit or reservation of its own (BUG-76). The worker sends a password reset email 1 to 6 seconds after the request, and only when the email has an account. Sharing a processor with the API, that work could slow the requests beside it and show which emails have accounts.

Have the host start each process again whenever it stops. The worker stops when it cannot write to the database, for example while the database is read-only, and does not start again by itself.

## Settings

Every setting below is required. A process that lacks one it needs does not start, and names it. Never set `APP_ENV` or `LOCAL_SERVICES_URL` in production. Keep values in the host's secret store, not in a file in the repository.

"API" below means the API, the worker and every command run in `api/`.

| Setting | Needed by | What it is |
| --- | --- | --- |
| `APP_HOST` | API, front end | The front end's domain, with no `https://` |
| `API_HOST` | API, front end | The API's public domain, for live updates and Stripe's webhooks |
| `API_INTERNAL_URL` | Front end | Where the front end reaches the API, such as `http://api.internal:8000` |
| `RELEASE_COMMIT` | API, front end | The commit being run. Set it when the front end is built and when each process starts |
| `DATABASE_URL` | API | `postgresql://...`, a direct connection, not a pooler that shares sessions. Its user must be able to create and drop a database |
| `SEAL_KEY` | API | Protects sealed maximums until the close. In `api/`: `uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Keep a copy outside the database: without it the maximums of live auctions cannot be revealed |
| `CSRF_SECRET` | API | Protects forms. `openssl rand -hex 32` |
| `MAIL_FROM` | API | The sender's address. Postmark must have its domain verified |
| `SUPPORT_EMAIL` | API | The support address |
| `ADMIN_EMAIL` | API | The first admin's email |
| `POSTMARK_API_TOKEN` | API | From Postmark |
| `STRIPE_SECRET_KEY` | API | From a Stripe sandbox, never live mode. With a live-mode key (`sk_live_…` or `rk_live_…`) the app opens no payment page and keeps no account: payments stop, no order turns Unpaid, and the team's log says the key is a live-mode key. Putting back a sandbox key restarts them, with each deadline moved by the stop |
| `STRIPE_WEBHOOK_SECRET` | API | From setup step 2 below |
| `R2_ACCOUNT_ID` | API | From Cloudflare |
| `R2_ACCESS_KEY_ID` | API | A key that can read and write both buckets |
| `R2_SECRET_ACCESS_KEY` | API | The same key's secret |
| `R2_BUCKET` | API | The private bucket: uploads and backups |
| `R2_PUBLIC_BUCKET` | API | The public bucket: the photos shown on pages |
| `R2_PUBLIC_BASE_URL` | API | `https://` and the custom domain connected to the public bucket. An `r2.dev` address is for development only |
| `SENTRY_DSN_API` | API | From the Sentry project for Python |
| `SENTRY_DSN_WEB` | Front end | From the Sentry project for Next.js. It is sent to browsers and is not a secret |
| `FINGERPRINT_REPO` | API | The public repository for fingerprints, as `owner/name` |
| `FINGERPRINT_REPO_TOKEN` | API | A token that may write that repository's contents |

## Set up the outside services once

1. **Cloudflare R2: let browsers upload photos.** In the private bucket, open **Settings**, then **CORS policy**, and save this with your own domain. Without it every photo upload fails.

   ```json
   [
     {
       "AllowedOrigins": ["https://<APP_HOST>"],
       "AllowedMethods": ["PUT"],
       "AllowedHeaders": ["Content-Type"]
     }
   ]
   ```

2. **Stripe: send payment events.** In the sandbox, add a webhook endpoint at `https://<API_HOST>/api/stripe/webhook` for `checkout.session.completed` and `checkout.session.expired`. Its signing secret is `STRIPE_WEBHOOK_SECRET`.
3. **Sentry: email the team about errors.** In each of the two projects, add an issue alert: when a new issue is created, send an email to the team, at most every 5 minutes.

Also point an uptime checker at `https://<API_HOST>/healthz/worker`, once a minute. The API tells Sentry that the worker has stopped when that address is asked for.

Your own proxy or host should not log the query of an address. Links in emails carry a token there.

## First deploy

1. Create the database and set every setting.
2. Build both apps from the commit, with `RELEASE_COMMIT` set to it:

   ```
   (cd api && uv sync --locked --no-dev)
   (cd web && npm ci && npm run build)
   ```

3. Make the tables. This is the only time the target is `heads`:

   ```
   (cd api && uv run --no-dev alembic upgrade heads)
   ```

4. Make the first admin. The name cannot be changed later. Running it again changes nothing:

   ```
   (cd api && uv run --no-dev python -m app.seed --name "<display name>")
   ```

   The account has no password. Once step 5 is done, the admin chooses **Forgot password?** on the sign-in page and sets one from the emailed link.
5. Start the API, the worker and the front end.
6. Run `bin/deployed-commit` and `bin/live-check` with `APP_HOST` and `API_HOST` set.

## Launch checklist

The founder signs each item before launch (REQ-16 AC11, D-18):

- [ ] No proof test fails: every script in `proof/` has run, and `proof/results/` shows no failure.
- [ ] `bin/verify-all` passes against production: the separate verifier passes the saved log of every closed auction.
- [ ] Staging and production are kept apart: separate databases, settings, `SEAL_KEY`s, buckets and fingerprint repositories, and no production data in staging.
- [ ] The deployment is set up for 99.5% uptime: two API copies, health checks that count only an exact 200, alerts within 5 minutes, and a tested rollback.
- [ ] A password reset request does not show whether an email has an account on the first real host (BUG-76): before launch, while nobody else uses it, run `proof/access/on-host` from another computer with the host's `DATABASE_URL`, `PROOF_RESET_API` and `PROOF_RESET_ORIGIN` set, as the script's first lines say. It needs none of the app's secrets. `DATABASE_URL` must reach the database from that computer, and its user must own the database and its tables. It first checks that the worker is running and that a request gets the expected answer, and stops if not, such as when `PROOF_RESET_ORIGIN` is not the front end's exact address (BUG-284). Then it sets the database read-only and ends its open connections, then makes the queue refuse jobs, then stops it replying, for about 16 minutes each, about 70 minutes in all. The worker stops while the database is read-only: start it again afterwards. The "Reset …" test accounts it adds stay, at Postmark's blackhole domain. If it stops part way, run the statements its first lines give to put the database back; the last of them reconnects the API copies, whose connections opened during the read-only time refuse writes until then. Restarting the API copies does the same. Commit the result file it writes to `proof/results/access/`. BUG-76 stays open until this passes.
- [ ] A replaced Stripe key still reads older payment pages (REQ-8 AC10): in the real sandbox, open a payment page, replace `STRIPE_SECRET_KEY` with a new key for the same account, restart, and check that the order still reads that page's session. Until this passes, AC10's part about older payment pages is unproven.

Signed: ____________________  Date: ____________

### Before changing how fingerprints are worked out

Stored fingerprints are never rewritten, so a change to the formula only verifies on logs written after it. Before such a change ships, run `bin/log-inventory` with `DATABASE_URL` set to each environment's database. It prints only three counts: log entries, closed auctions and published fingerprints. If any environment but development holds a log entry or a published fingerprint, stop and ask the founder. Development is rebuilt by naming a new `POD_DATABASE` and loading the sample data again.

## Later deploys

`./release` takes a backup first, and waits until it is stored, before every release that changes any file: `release.config` sets `release.migrations=**/*`. A release that changes no file takes no backup and deploys nothing new. If `bin/backup` exits with an error, `./release` stops before merging. So every release needs, on the computer that runs it, the production `DATABASE_URL`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` and `R2_BUCKET`, and the tools [`bin/backup` needs](#back-up). It runs `bin/backup` from the checkout it starts in, while the database still has the deployed release's tables. The new commit's backup can need a column its migrations have not added yet, so start it from the deployed commit, with `APP_HOST` and `API_HOST` set (BUG-267):

```
git fetch origin
git checkout --detach "$(bin/deployed-commit)"
./release merge
```

Then:

1. Check out the new commit, the one `./release` merged into `release`, and build both apps from it, as above. The migrations in step 2 also run from this checkout:

   ```
   git fetch origin
   git checkout --detach origin/release
   ```

2. Run the app's migrations. They only add to what the running release uses, so it keeps working:

   ```
   (cd api && uv run --no-dev alembic upgrade app@head)
   ```

3. Start new copies of the API and the front end beside the old ones. Send each traffic once its `/healthz` answers 200.
4. Stop the old copies, and restart the worker on the new commit.
5. Run `bin/deployed-commit`. It prints the commit, or fails if the two apps differ. Then run `bin/live-check`, which also runs the separate verifier over the newest closed auction's saved log.

## Roll back

Aim to finish within 10 minutes.

1. Start the previous build of the front end, the API and the worker, with its own `RELEASE_COMMIT`.
2. Send traffic to it once `/healthz` answers 200, then stop the bad copies.
3. Leave the database as it is. Each release's tables still serve the release before it, and each release's API still serves the front end before it (see [Endpoints stay compatible](#endpoints-stay-compatible)).
4. Run `bin/deployed-commit` and `bin/live-check`.

Undo a migration only if it did harm itself: `(cd api && uv run --no-dev alembic downgrade app@-1)`. Back up first. This loses whatever the new tables or columns held.

## Endpoints stay compatible

`checks/types` runs `bin/api-compat` on every pull request (REQ-31). It needs the network: it fetches the `release-*` tags from GitHub (`origin`), takes the newest by version order (`release-2027-01-05-10` is newer than `release-2027-01-05-9`) and compares `api/openapi.json` with the same file at that tag. It fails on a removed path, method or success status, a response field removed or no longer always present, a changed field type, a value removed from a response's list or a request's accepted values, a newly required request field or query value, a tightened request limit, and a request that stops accepting what it took: a property removed from a request object that refuses unlisted ones (`additionalProperties: false`), a request field or query value that gains an `enum` or `const`, and a request value with no type that gains one.

- No `release-*` tag yet: it says so and passes.
- The tags cannot be fetched: it fails with "cannot reach GitHub to fetch release tags". Run it again once online.
- The newest tag has no `api/openapi.json`: it fails.

A deliberate break needs one line in `api/compat-exceptions.txt`, in the same pull request, with a reviewer's approval. The line has four parts separated by tabs: the newest `release-*` tag (the next release has no name yet), the method and path and the change exactly as `bin/api-compat` printed them, and the reason:

```
release-2027-01-05-10	GET /api/watchlist	removed path	The front end stopped calling it in release-2027-01-05-10
```

A line counts only while its tag is the newest. After the next release the check prints it as stale; delete it in a later pull request.

## Back up

The worker backs up the database by itself. Once the newest backup is 24 hours old, its minute sweep dumps the database to `backups/` in the private bucket and records the run in `ops_runs`. It keeps the latest 30 and deletes older ones; nothing else in the bucket is touched. A worker that was down catches up on its first sweep. A failed backup is tried again at the next sweep. Sentry gets the first failure since the last backup that passed.

The worker's computer needs `pg_dump` and `pg_restore` of the database's major version, 19.

To take one now, from any computer:

```
bin/backup
```

It dumps the database to the private bucket, waits until it is there and prints the file's name, such as `backups/2026-12-19T17-30-00Z.dump`. The computer needs:

- `DATABASE_URL`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` and `R2_BUCKET`;
- `pg_dump` of the database's major version, 19;
- uv. `bin/setup --tools` installs it.

### The monthly restore test

Once the last restore test that passed is 30 days old, the worker restores the newest backup into a temporary database on the same server, named after yours with `_restore_test` on the end. It checks every closed auction's log there, as the verify page does, and then drops that database. The result is recorded in `ops_runs`. A failed test alerts Sentry and is tried again a day later. The database user in `DATABASE_URL` must be allowed to create and drop databases.

### Alerts

The sweep tells Sentry once, with an error, when:

- no backup has passed for over 26 hours: "no backup has passed for over 26 hours";
- no restore test has passed for over 35 days: "no restore test has passed for over 35 days".

The Sentry alert of "Set up the outside services once" emails these to the team. Each one is sent once for each time it happens, however many sweeps see it. To check by hand, in `psql`:

```
SELECT kind, started_at, finished_at, result, stored_file FROM ops_runs ORDER BY started_at DESC LIMIT 5;
```

## Restore

Restore by hand after the database is lost or damaged. The restore test does steps 2 and 3 into a temporary database each month, so they are known to work.

1. Stop the front end, the API and the worker.
2. Download the newest file under `backups/` in the private bucket, from Cloudflare's dashboard. `ops_runs` names it: the newest `backup` row with `passed` and a `stored_file`. It should be at most 24 hours old; an older one means the nightly backups stopped (see [Alerts](#alerts)), and more is lost.
3. Make an empty database and restore into it. Never restore over the old one:

   ```
   createdb --maintenance-db="<server address>" lotline_restored
   pg_restore --exit-on-error --single-transaction --no-owner --no-privileges --dbname="<address of lotline_restored>" <file>
   ```

   If `pg_restore` stops with an error, nothing was restored. Try the backup before it.
4. Set `DATABASE_URL` to the new database, and keep `SEAL_KEY` as it was: with any other key, no live auction can close. The API and the worker check this at their start: if `SEAL_KEY` cannot open the seals of an auction still live, neither starts, and each says `SEAL_KEY cannot open the seals of the live auctions` and to put back the key the backup was made with. Nothing was changed: put back that key and start them again. With no live auction holding a sealed bid, any valid key starts. Run `(cd api && uv run --no-dev alembic current)` and check that both branches show a revision.
5. Start the API, the worker and the front end, then run `bin/live-check`.

Bids made after the backup are lost. Your database service may offer recovery to a point in time, which loses less.

`proof/operations/run restore` follows these steps word for word in the proof setup, from the worker's nightly backup into a fresh environment (REQ-17 AC9). `proof/operations/run rollback` and `proof/operations/run deploy` do the same for [Roll back](#roll-back) and [Later deploys](#later-deploys) while people bid. See [proof/operations/README.md](../proof/operations/README.md).

## Migration commands

There are two branches, the app's and Procrastinate's, so the bare target `head` fails. Always name one:

| To | Run in `api/` |
| --- | --- |
| Set up an empty database | `uv run alembic upgrade heads` |
| Release a change | `uv run alembic upgrade app@head` |
| Undo the app's last change | `uv run alembic downgrade app@-1` |
| See where the database is | `uv run alembic current` |

## Upgrade Procrastinate

Procrastinate's own migrations cannot be undone except by restoring a backup. So a new version is a pull request and a release of its own. In the pull request:

1. Change the version in `api/pyproject.toml` and run `uv lock` in `api/`.
2. Put the newest revision on the `procrastinate` branch in `api/alembic/procrastinate-head.txt`. `uv run alembic heads` prints it. `bin/rules` fails until they match.

In the release:

1. Run `bin/backup`. `./release` does this.
2. Run the new `pre` revisions: `uv run alembic upgrade <newest revision with _pre_ in its file name, before the first new _post_ one>`.
3. Deploy the new commit and restart the worker.
4. Run the new `post` revisions: `uv run alembic upgrade procrastinate@head`.

If one version has `pre` revisions after `post` ones, go through them in order, and deploy after the first group of `pre` revisions. Procrastinate's release notes say when that matters.
