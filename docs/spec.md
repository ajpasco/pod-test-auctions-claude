# Tech spec: Lotline

Chosen tier: Medium

Chosen stack: Next.js front end, FastAPI (Python) API, PostgreSQL

Chosen host: none yet

Full tests on: GitHub

The founder chose Medium with their own stack on 2026-12-19. The tiers and picks below are kept as the founder saw them. `## Engineering: Medium` and `## Baseline for Story 0` are written for that choice. The stack rules are in `rules/fastapi.md` and `rules/nextjs.md`, and the release keys are in `release.config`.

`Full tests on: GitHub` is the line from the founder's `idea/tech-spec.md`. `checks/test` reads it, and only the founder changes it.

**Phase 2.** On 2026-12-23 the founder approved phase 2 of the PRD: REQ-18 to REQ-32, without REQ-30 and REQ-33, and the decisions D-1, D-2, D-5 and D-7 to D-24 of `idea/phase-2/prd.md`. The tier, the stack, the host and the `Full tests on:` line are unchanged, and phase 2 adds no service, job queue or dependency. The engineering section, the baseline, both rules files and `release.config` now cover it. `### Phase 2: what changes` lists the changes in one place, and `idea/phase-2/tech-spec.md` gives the founder's file-level notes for each. Where those notes and this spec differ, Assumptions says why.

Numbers in square brackets point to `## Sources`.

## What the PRD asks for

- **Users.** Bidders, sellers, admins and signed-out visitors. The app is invite-only, for users in the United States.
- **Data.** Accounts, listings with 1 to 8 photos, bids, a public bid log per auction that is never changed, orders, ratings, an admin log and each user's notices (REQ-23).
- **Hard parts.** Simultaneous bids (REQ-3), closes that happen once and on time (REQ-4), live updates within 1 second on every page that shows a lot (REQ-5, REQ-21), payment events recorded once (REQ-8), emails sent once (REQ-7), results anyone can check with the founder's own fingerprint formula (REQ-10, REQ-19) and a server that still serves the front end of the release before (REQ-31).
- **Targets.** 1,000 people watching one auction at 50 bids a second (REQ-16 AC5). A bid answered within 500 ms and a page loaded within 2 seconds, for 95% of requests (REQ-16 AC4). Search within 1 second across 100,000 listings (REQ-16 AC4). Deploys without downtime and a rollback within 10 minutes (REQ-16 AC8). Backups at least daily (REQ-16 AC7) and before every release (REQ-32).
- **Founder's picks.** Next.js front end, FastAPI (Python) API and PostgreSQL, from `idea/tech-spec.md`. No host: the founder handles deployment. For phase 2, the technical notes in `idea/phase-2/tech-spec.md`, as the approved decisions settle them.

## Tiers

Every tier uses the founder's whole stack: a Next.js front end, FastAPI for the back end and PostgreSQL.

| Tier | Architecture | Stack | Capacity | Build time | Monthly cost |
| --- | --- | --- | --- | --- | --- |
| Simple | monolith, layered (one app, folders by job) | Not offered with this stack | – | – | – |
| Medium | front end + back-end API, layered or feature folders | Next.js 16.5 front end, one FastAPI API with a worker, one PostgreSQL database | About 2,000 concurrent users, including 1,000 watching one auction at 50 bids a second (estimate) | 30–120 AI hours (about 60 stories) | About $15 for outside services, plus hosting |
| Complex | services split by product area, domain-driven (each service owns its data, a bounded context) | Next.js 16.5 front end, six FastAPI services, each with a worker and a PostgreSQL database, a message broker and a gateway | 10,000+ concurrent users, with each service scaled on its own (estimate) | 46–184 AI hours (about 92 stories) | About $44 for outside services, plus hosting |

Hosting is not priced, because the founder has chosen no host and handles deployment.

Build time counts 30 minutes to 2 AI hours for each expected story, and is given two ways. **Option A, one by one:** each story builds after the last merges. **Option B, graph:** stories that need nothing from each other build at the same time, two at once unless the founder picks more. Option B takes from a little over half of Option A's time, when features stand apart, to the same time, when they form one chain. Total AI hours and cost stay about the same, plus the checks each story repeats after another merges, and more at once spends usage faster. The founder chooses after the stories are planned.

### Simple: one app

Not offered: the founder's stack is a Next.js front end and a separate FastAPI API, which are two apps and cannot be one, so the tiers start at Medium.

### Medium: front end and back end

1. **Stack, parts and hosting.** A Next.js 16.5 front end [1] and a FastAPI API on Python 3.14 [3], deployed separately, sharing one PostgreSQL database. The API pushes live updates over WebSocket (REQ-5). A worker, from the API's code, closes auctions on time (REQ-4 AC4) and runs Procrastinate tasks [6] queued in that database: email (REQ-7), photo sizes (REQ-2), fingerprint publishing (REQ-10 AC7), the payment deadline (REQ-8 AC4), invite expiry (REQ-11 AC3) and backups (REQ-16 AC7). Deploys without downtime (REQ-16 AC8) need two API copies, and FastAPI's WebSocket example works in one process only [4], so PostgreSQL LISTEN/NOTIFY carries each update to every copy. No host is chosen.
2. **Handles.** About 2,000 concurrent users on two API copies of 1 CPU and 2 GB each, including 1,000 watching one auction at 50 bids a second: an estimate until the load test (REQ-17 AC7) runs. 100,000 listings in PostgreSQL's full-text search, and millions of bids. It suits a front-end team and a Python back-end team, up to six people. It is outgrown when one area, such as bidding, must scale or deploy apart.
3. **Build and cost.** About 60 stories. Option A: 30–120 AI hours. Option B: from 17–66 hours to the same 30–120. Monthly, at the pilot use assumed under Outside services (200 accounts, 200 listings, 5,000 emails): Postmark $15 [7]; Cloudflare R2 [9], Sentry Developer [11] and GitHub [14] $0; a Stripe sandbox $0 (estimate, no source). About $15, plus hosting.
4. **Moving up.** Split the API into services by product area, each with its own database and worker, and add a message broker and a gateway: 50–100 AI hours (estimate). The front end, the bid log's format, the verifier and its test cases stay.

### Complex: services by product area

1. **Stack, parts and hosting.** The same Next.js front end, and six FastAPI services behind a gateway. Each service owns a PostgreSQL database.
   - **Accounts**: users, sessions, invites, profiles, ratings and the admin log (REQ-1, REQ-9, REQ-11, REQ-15), so personal data sits in one place.
   - **Catalog**: listings, photos, search and watchlists (REQ-2, REQ-6, REQ-7 AC1), so search scales apart from bidding.
   - **Auctions**: bids, closes, the bid log and live updates (REQ-3, REQ-4, REQ-5, REQ-10), the part under load at a close.
   - **Payments**: orders, payment events and fees (REQ-8), so money code stays small.
   - **Notifications**: email and its settings (REQ-7), so retries never slow a bid.
   - **Verification**: publishing final fingerprints (REQ-10 AC7), with code that cannot write bids.

   Each service runs a Procrastinate worker [6] on its own database, for its nightly backup (REQ-16 AC7) and its timed work: Auctions closes auctions (REQ-4 AC4), Payments expires unpaid orders (REQ-8 AC4), Catalog sizes photos, Notifications sends email, Verification publishes fingerprints and Accounts erases expired invites. RabbitMQ carries events such as "auction closed" between services. The gateway gives the front end one address. Sentry Team monitors everything. No cache: the PRD needs none.
2. **Handles.** 10,000+ concurrent users (estimate), with Auctions scaled alone and a database sized for each area. It suits three or more teams deploying separately. It is outgrown only when the app must run in several regions.
3. **Build and cost.** About 92 stories. Option A: 46–184 AI hours. Option B: from 25–101 hours to the same 46–184. Monthly: Postmark $15 [7] and Sentry Team $29 [11], the rest $0 as in Medium. About $44, plus hosting for the front end, gateway, broker, six services, six workers and six databases.
4. **Moving up.** This is the top tier.

### Recommendation

**Medium.** The founder's tech spec, `idea/tech-spec.md`, says "Chosen tier: Medium" and "Chosen stack: Next.js front end, FastAPI (Python) API, PostgreSQL". `docs/prd.md` records it under Founder's words: "It names tier Medium and the stack Next.js front end, FastAPI (Python) API, PostgreSQL." That stack is two apps, which is Medium's shape and cannot be Simple's one app. Nothing in the PRD calls for Complex: Medium meets every requirement, including the load targets.

Move up to Complex when either of these happens:

- A second back-end team needs to deploy its own area on its own schedule.
- The published load test (REQ-17 AC7) shows fewer than 95% of bids answered within 500 ms with four copies of the API running.

## Picks for Medium

The founder may replace any pick. Prices are monthly.

### The stack

| Part | Pick | Why | Monthly | Alternatives |
| --- | --- | --- | --- | --- |
| Front end | Next.js 16.5 (App Router) in TypeScript, at 16.5.2 or later [1][2] | The founder's choice. Pages render on the server for the 2-second page target (REQ-16 AC4). 16.5.2 has the security fixes of December 15, 2026 [2]. | $0 | Remix; SvelteKit |
| API | FastAPI 0.168 on Python 3.14, with SQLAlchemy 2, Alembic and Pydantic [3][5] | The founder's choice. Typed requests and responses, WebSockets for REQ-5, and Alembic for database changes that can be reversed (REQ-16 AC7). | $0 | Django with Channels |
| Database | PostgreSQL | The founder's choice. One database holds the app's data, the job queue, live-update messages and search (REQ-6). | Part of hosting | None: the founder chose it |
| Background jobs | Procrastinate 3.12, with its queue in PostgreSQL [6] | The founder's tech spec picks it. It runs timed tasks with locks and needs no extra service. Its project page asks for more maintainers [6], a risk to watch. Its own database changes cannot be reversed [45]: see Assumptions. | $0 | Celery or arq, each of which needs a separate broker, such as Redis [15] |

The tech spec's other tools all carry over unchanged. `## Engineering: Medium` says where each is used:

- **Front end:** Node.js LTS, TypeScript with `tsc`, ESLint, Playwright in Chromium, Node's test runner and Sentry's Next.js SDK.
- **API and worker:** uv, Ruff, mypy, pytest, pwdlib with Argon2, Pillow with pillow-heif for HEIC photos (REQ-2), and Sentry's Python SDK.
- **Scans and load (REQ-16 AC3, REQ-17):** pip-audit, npm audit, Dependabot and k6.

Only `render.yaml` is dropped, with Render.

### Where it runs

No host. The founder's words: "No host: ignore Render in the tech spec; build it to production standards and I will handle deployment." No host is offered here, and hosting is not priced.

The app is built ready for a standard host. It reads every setting from the environment, uses a standard PostgreSQL database, has a health check on each app and comes with written steps to deploy, back up, restore and roll back. It ships no deploy settings and no deploy previews. The founder's deployment needs to provide:

- Three long-running processes: the front end (Node.js), the API (Python, with WebSocket connections kept open) and the worker (Python). A host that runs only short-lived functions does not fit.
- Two copies of the front end and of the API during a deploy, with traffic sent only to copies whose health check passes (REQ-16 AC8).
- One PostgreSQL database for each environment, with staging and production kept apart. Its user must be allowed to create and drop a temporary database, for the monthly restore test (REQ-16 AC7).
- A direct connection from the API and the worker to that database. Live updates use LISTEN, which belongs to one database session [25], so a pooler that shares sessions between clients cannot carry it.
- `pg_dump` and `pg_restore` of the database's major version where the worker runs, for backups and the restore test (REQ-16 AC7).
- A step that runs database migrations before each release.
- HTTPS on the front end's address and on the API's public address.

### Outside services

None of these depends on a host, so each stands with no host chosen.

**Expected use during the pilot.** The PRD gives no numbers, so the costs below assume:

- Up to 200 invited accounts and 200 listings.
- About 5,000 emails a month, which is 25 for each account.
- Four photos of 3 MB for each listing: about 2.4 GB of originals and under 1 GB of resized copies.
- The latest 30 nightly backups kept, each under 100 MB: about 3 GB.

That is under 7 GB of storage. If every listing carried the PRD's limit of 8 photos of 10 MB, it would be about 20 GB.

| Service | Pick | Why | Monthly | Alternatives |
| --- | --- | --- | --- | --- |
| Payments | A Stripe sandbox, with Stripe's hosted payment page and webhooks [12][13] | REQ-8: no real money moves, and card details never reach the app. Stripe documents how to handle an event sent twice [13], which REQ-8 AC2 needs. | $0 (estimate, no source) | Paddle's sandbox; an Adyen test account |
| Email | Postmark Basic: 10,000 emails, then $1.80 for each 1,000 more [7] | REQ-1 and REQ-7: invites, confirmations, resets and auction emails. The expected 5,000 a month fit. Postmark's free plan stops at 100 a month [7]. | $15 | Resend, free up to 3,000 a month and 100 a day, or $20 for 50,000 [8]; Amazon SES |
| Photo and backup storage | Cloudflare R2, through its S3-compatible API [9] | REQ-2 photos and REQ-16 AC7 backups. Storing them outside the app's disk lets a second copy of the app run. 10 GB is free. More costs $0.0185 per GB; accounts opened before January 1, 2027 pay $0.015 until March 15, 2027. Downloads are free [9]. | $0 at the expected 7 GB. About $0.19 at 20 GB | Amazon S3; any S3-compatible storage |
| Error tracking | Sentry Developer: 1 user, 5,000 errors a month, alerts by email [11] | REQ-16 AC9: error alerts within 5 minutes. | $0. Team, for more than one user, is $29 [11] | Honeybadger |
| Fingerprint copy | A public GitHub repository, one commit for each closed auction [14] | REQ-10 AC7: a copy outside the app. The PRD settles on a public code repository. | $0 | A public feed on another domain |

Total for the pilot at the expected use: about $15 a month, plus hosting.

Backups with no host: the worker writes a database dump to private storage every 24 hours and keeps the latest 30. Every 30 days it restores the latest dump into a temporary database on the same server, checks every auction log and drops it. No spare database is needed. A managed database's own recovery features are extra and are not relied on.

### Founder-only settings

Only the founder knows these values. Production refuses to start until each is set.

- `APP_HOST`: the front end's domain.
- `API_HOST`: the API's public domain, used for live updates and Stripe's webhooks.
- `MAIL_FROM` and `SUPPORT_EMAIL`: the sender and support addresses. Postmark needs the sender's domain verified. From phase 2 the app shows `SUPPORT_EMAIL` to any bidder whose bid is refused (REQ-18), so it must be an address the founder reads.
- `ADMIN_EMAIL`: the first admin's email.
- `POSTMARK_API_TOKEN`.
- `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`, from a Stripe sandbox.
- `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET` (private: uploads and backups), `R2_PUBLIC_BUCKET` and `R2_PUBLIC_BASE_URL` (public: the photos shown on pages). `R2_PUBLIC_BASE_URL` is a custom domain connected to the public bucket. An `r2.dev` address is rate-limited and meant for development only [10].
- `SENTRY_DSN_API` and `SENTRY_DSN_WEB`.
- `FINGERPRINT_REPO` (owner/name) and `FINGERPRINT_REPO_TOKEN`, a token that may write that repository's contents.

The founder's deployment also sets five values that Render would have supplied. Production refuses to start without them too.

- `DATABASE_URL`: the PostgreSQL database. The monthly restore test uses the same server, so it needs no setting of its own.
- `API_INTERNAL_URL`: where the front end reaches the API.
- `SEAL_KEY`: the secret that protects sealed maximums until the close. It is a Fernet key, 32 random bytes in URL-safe base64 [41], and the app refuses any other shape. Make one in `api/` with `uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Keep a copy outside the database: without it, the maximums of auctions then live cannot be revealed.
- `CSRF_SECRET`: a random secret for form protection, at least 32 bytes. `openssl rand -hex 32` makes one.
- `RELEASE_COMMIT`: the commit being run, set when the front end is built and when each process starts. `/version`, Sentry and the front end's check for a page from an older release use it.

The founder also sets up three things outside the app. `docs/deploy.md` gives each step.

- CORS rules on the private bucket that allow `PUT` from `https://<APP_HOST>` with a `Content-Type` header. The browser uploads photos straight to R2, and without the rules every upload fails [38][58].
- A webhook endpoint in the Stripe sandbox at `https://<API_HOST>/api/stripe/webhook`, for the `checkout.session.completed` and `checkout.session.expired` events. Its signing secret is `STRIPE_WEBHOOK_SECRET` [13].
- A Sentry alert rule that emails the team when a new error arrives (REQ-16 AC9).

## Engineering: Medium

A Next.js front end and a FastAPI API run as separate long-running processes. A Python worker, started from the API's code, closes auctions and runs background tasks. All three share one PostgreSQL database. The browser talks to the front end, with four exceptions: live updates come straight from the API over WebSocket, photos upload to and load from Cloudflare R2, and card details are typed on Stripe's page.

No host is chosen, so the diagram shows the founder's deployment as one box. Everything outside it is an outside service.

### Architecture diagram

```mermaid
flowchart LR
  browser["Browser"]
  subgraph deployment["The founder's deployment (no host chosen)"]
    web["Front end: Next.js 16.5 on Node.js, two copies during a deploy"]
    api["API: FastAPI on Python 3.14, REST and WebSocket, two copies during a deploy"]
    worker["Worker: closer loop and Procrastinate tasks"]
    db[("PostgreSQL: app data, bid log, sessions, notices, job queue, live-update messages")]
  end
  r2private[("Cloudflare R2, private bucket: uploaded photos, nightly backups")]
  r2public[("Cloudflare R2, public bucket: resized photos")]
  stripe["Stripe sandbox"]
  postmark["Postmark"]
  github["GitHub: public fingerprint repository"]
  sentry["Sentry"]
  browser -- "pages and /api calls (HTTPS, session cookie, CSRF header)" --> web
  web -- "/api calls passed on, and server-side fetches (API_INTERNAL_URL)" --> api
  browser -- "WebSocket on API_HOST: one-minute ticket as the first message, lots to follow" --> api
  api -- "live updates: price, end time, bid count, increment, your status, and a sign that a new notice waits" --> browser
  browser -- "photo upload to a signed URL (HTTPS)" --> r2private
  browser -- "photo downloads (HTTPS)" --> r2public
  browser -- "card details on Stripe's payment page" --> stripe
  api -- "SQL: bids under a row lock, notice rows, NOTIFY on commit" --> db
  db -- "LISTEN: auction events, ended sessions and new notices to every API copy" --> api
  worker -- "SQL: opens, closes, reveals, notice rows, NOTIFY on commit, job queue, heartbeat" --> db
  worker -- "reads uploads, writes and reads backups" --> r2private
  worker -- "writes resized photos" --> r2public
  api -- "creates the Checkout session" --> stripe
  stripe -- "payment events (signed webhook on API_HOST)" --> api
  worker -- "reads a Checkout session, and expires it at the deadline" --> stripe
  worker -- "email" --> postmark
  worker -- "final fingerprint and log (one commit)" --> github
  browser -- "browser errors" --> sentry
  web -- "errors" --> sentry
  api -- "errors, stale-worker alert" --> sentry
  worker -- "errors" --> sentry
```

### Code structure

One repository holds both apps.

- **API.** FastAPI's Bigger Applications layout [16]: `app/main.py`, `app/dependencies.py` and `app/routers/`, in a project that uv manages [22]. Packages for each area of the product are added beside `routers/`, so routers stay thin. These are Medium's feature folders. The page's `internal/` folder is left out, because no code here is shared with another project.
- **Front end.** The Next.js strategy "Store project files outside of `app`" [30]: `app/` holds routes only, grouped by area with route groups, and shared code lives in `components/` and `lib/`. The lot dialog (REQ-14 AC4) is a route of its own, shown over the catalog with an intercepted route in a named slot, the pattern Next.js gives for a details view over a list [30][54].

```
web/                         Next.js front end (TypeScript)
  app/                       Routes only: page, layout, loading, error, not-found, default and route files
    layout.tsx               Root layout: loads Geist, links styles/, writes the browser's three settings on <html>
    (public)/                Browse, search, lot, verify and profile pages
      layout.tsx             Shows the page with the @dialog slot over it
      @dialog/               Named slot for the lot dialog
        default.tsx          Shows nothing while no lot is open
        (.)lots/[lot]/       The lot, opened from the catalog: the dialog over the page behind it
      lots/[lot]/            The lot's own web address, opened directly: the catalog with the same dialog over it
    (account)/               Invite sign-up, sign-in, password reset, settings, watchlist, My bids, orders
    (sell)/                  Listing form, preview and My listings
    admin/                   Admin pages
    healthz/route.ts         Health check
    version/route.ts         Prints RELEASE_COMMIT
    global-error.tsx         Sends render errors to Sentry
  components/                Shared UI, one folder per piece (lot card, bid form, dialog, countdown, pager, icon).
                             Phase 2 adds notice-bell/ (REQ-23) and report-refusal/ (REQ-18)
  lib/
    api/                     The one way to the API: a wrapper for each resource around generated/, which comes
                             from api/openapi.json and is never edited by hand
    features/                One file for each area: its name, address, icon, and whether its menu item shows yet
    live.ts                  The WebSocket connection: ticket, lots to follow, reconnect, catch-up and the new-notice sign
    format.ts                Prices, times and time left, as REQ-13 and REQ-26 show them
    messages.ts              Messages the front end owns: "That didn't go through. Try again." and "Reconnecting"
    log.ts                   The front end server's log lines: JSON, the user's ID, no query, "[email]" for an email address
    env.ts                   Server settings, read and checked once. Imports server-only
    public-env.ts            The browser's three settings, read from <html>
    sentry-options.ts        What Sentry may collect, shared by the server and the browser
    verify/                  The verifier and the increment table. Runs in the browser and under Node
  styles/tokens.css          Every colour, font, type size, radius and shadow, for light and dark
  styles/fonts/              The Geist font file, loaded by the root layout with next/font/local
  styles/                    Other shared CSS. Each component's own CSS is a CSS Module beside it
  proxy.ts                   Passes /api calls to the API and sets the security headers
  instrumentation.ts         Checks settings and starts Sentry when the server starts. Logs a page's error
  instrumentation-client.ts  Starts Sentry in the browser, before React starts
  tests/                     Node's test runner: lib/ unit tests and the shared vectors
  e2e/                       Playwright tests in Chromium
api/                         FastAPI back end (Python, managed with uv)
  app/
    main.py                  Creates the app, includes the routers, registers the error handlers, starts and stops the live listener
    dependencies.py          Database session, current user, confirmed-email and suspension checks, admin check, CSRF check, rate limits
    settings.py              Settings from the environment. Refuses to start if one is missing
    observability.py         Sentry, with what it may collect, and JSON logs
    refusals.py              The base class of every refusal: its status, code, message and field
    jobs.py                  What a feature hands tasks.py to start after its commit
    routers/                 HTTP and WebSocket endpoints, one module per resource. Thin
    schemas/                 Pydantic request and response models, one module per resource
    auctions/                The auction rules as plain Python: scheduling, opening, bidding, price, increments, extension, closing, cancelling, the database clock
    log/                     The chained bid log: entries, fingerprints, seals, reveals, the saved-log file, publishing
    accounts/                Invites, sign-up, passwords, sessions, link tokens, email confirmation, profiles, ratings, deletion
    listings/                Listing rules, photos, search, watchlist
    payments/                Orders, Stripe Checkout, settling a payment, payment events, fees, the 48-hour deadline
    admin/                   Admin actions and the admin log
    notify/                  Notification rows, the bell's notices, email text, sending through Postmark
    live/                    The LISTEN connection, connected viewers, tickets
    storage.py               R2: signed upload URLs, reading and writing objects
    ops/                     Backup, restore test, the checks for whether either is due, worker heartbeat
    db/                      SQLAlchemy models, engine and session. No business rules
    tasks.py                 The Procrastinate app and every task. Each task calls one function in a package above
    worker.py                Worker entry point: the closer loop plus the Procrastinate worker
    seed/                    First admin, the sample accounts and auctions that bin/sample-data loads, load-test listings
  local/                     Stand-ins for the outside services, and the tamper tool, for development and tests.
                             Outside the app, and refuses to run with production settings
  alembic.ini                Lists two sets of revisions: the app's below, and Procrastinate's from the installed package
  alembic/versions/          Every schema change of the app, on the branch labelled app, with an upgrade and a downgrade
  alembic/procrastinate-head.txt  The newest Procrastinate revision the code expects. bin/rules keeps it true
  tests/                     pytest: rules, endpoints, permissions, tasks, concurrency
  openapi.json               The API's schema, written by a script and compared in CI
  compat-exceptions.txt      Each deliberate break of that schema, with its reason and the release tag it is measured from (REQ-31)
tests/vectors/               Shared JSON cases for price, increments, fingerprints and seals, run in Python and JavaScript.
                             sample-1268.json is the founder's sample record (REQ-19 AC3)
tools/verifier/              The separate verifier: node verify.mjs auction-log.json
load/                        k6 scripts for the load tests (REQ-17 AC7 and AC8)
proof/                       The other REQ-17 scripts, their production-like Docker Compose setup, and results/, which the founder publishes as written
bin/                         setup, dev, rules, generate-client, api-compat, backup, deployed-commit, live-check,
                             log-inventory, verify-all, tamper, and the sample-data scripts
checks/                      test, lint, types, and env.sh, the made-up settings those three run with
compose.yaml                 PostgreSQL for development and tests
docs/deploy.md               Written steps: deploy, migrate, back up, restore, roll back
```

Business rules live in the API's area packages, above all `api/app/auctions/` and `api/app/log/`. Routers, tasks and pages hold none. The front end repeats two rules only, the price rule and the increment table in `web/lib/verify/`, because the verify page must recompute a result without trusting the server (REQ-10 AC4). The shared vectors keep both copies equal.

The path of one bid through the code:

1. The bid form, a client component, calls `lib/api` to post to `/api/auctions/{id}/bids` on the front end's own address, with the session cookie, a CSRF header and a token made when the review step opened.
2. `proxy.ts` passes the call to the API at `API_INTERNAL_URL` [32][34].
3. `routers/bids.py` resolves the user through `dependencies.py` (signed in, email confirmed, not suspended), checks the CSRF token and calls `auctions.bidding.place`.
4. In one transaction, `place` locks the auction's row, reads the database clock, counts the bid against the account's rate limit and checks the rules. It saves the bid and its sealed log entry, recomputes the leader and price with `auctions.price`, and extends the end if the bid fell in the last two minutes. Through `notify.queue.add` it inserts the outbid notification row, and the ending-soon row when the lot ends within the hour (BUG-192). It issues `NOTIFY` for the auction, and `queue.add` issues one for each person who has a new notice.
5. PostgreSQL delivers a notification only when the transaction commits [25]. Every API copy's LISTEN connection receives them. It sends the lot's new state to its viewers of that lot, and the new-notice sign to the outbid person's pages.
6. After the commit, the router defers the task that sends the outbid email.
7. The API returns the receipt as a `schemas` model, and the bid form shows it. A refusal instead returns the PRD's message with a stable code and the support address, and the form shows it with **Report a problem** (REQ-18).

### Data model

All tables live in one PostgreSQL database, beside Procrastinate's own tables. SQLAlchemy models in `api/app/db/` define them, and Alembic migrations create them. Money is whole cents in `bigint` columns ending `_cents`. Times are `timestamptz` in UTC, in columns ending `_at`.

| Table | Holds | Key rules |
| --- | --- | --- |
| users | Email, display name, password hash, email confirmed at, admin flag, suspended at, email settings, deleted at, notices seen ID | Unique email and display name. Deleting an account clears the personal fields and keeps the row, so other rows can show "Deleted user". `notices_seen_id` is the newest notice the user's bell panel has shown, empty until the first (REQ-23 AC6). Only rows of the kinds the bell lists are compared with it. Deletion clears it too. |
| sessions | Token hash, user, expires at | 30 days. Deleted at sign-out, and all of a user's at a password reset or deletion (REQ-1 AC7). |
| account\_tokens | Kind (confirm email, reset password), token hash, user, expires at, used at | Single use: 24 hours to confirm, 1 hour to reset, counted from the request. The hash is empty until the email's task makes the token. |
| invites | Invited email, token hash, admin action, new account, used at, expires at | Single use, 7 days from the invite. The hash is empty until the email's task makes the token. The email is erased when the invite is used or expires (REQ-11 AC3). |
| listings | Seller, lot number, title, description, category, location, starting price, length, start, status, search vector | Unique lot number. A GIN index on a stored `tsvector` column serves REQ-6 [26]. The category is one of Watches, Cameras, Design, Fashion, Cars, Music and Other (REQ-28 AC6). |
| listing\_category\_before | Listing, the category it had before the phase 2 list | Written once by the category revision, so its downgrade can put each listing back. Dropped two releases later. |
| listing\_photos | Listing, position, upload key, resized keys, checked at | 1 to 8 for each listing |
| auctions | Listing, status, starts at, ends at, current price, leading bid, bid count, closed at | Its row is locked for every bid, open, close and cancel |
| auction\_bidders | Auction, user, bidder number | Unique per auction. The seller is number 0. The user link is cleared when the account is deleted. |
| bids | Auction, bidder number, maximum, sequence, client token, receipt code | Unique sequence per auction. A unique client token per user and auction stops double submits (REQ-3 AC13). |
| bid\_seals | Bid, salt (encrypted with `SEAL_KEY`), revealed at | The salt is revealed only at the close |
| log\_entries | Auction, sequence, kind, data, previous fingerprint, fingerprint | Append-only: a database trigger refuses UPDATE and DELETE. Unique sequence per auction. Phase 2 changes how the fingerprint is worked out (REQ-19), not the columns. |
| watches | User, auction | One per pair |
| notifications | User or invite, kind, subject, claimed at, sent at, skipped at | One per recipient, kind and subject, so each email goes out once (REQ-7 AC3). An invited person has no account yet, so an invite email's row points to the invite. The subject of a link email is its token row, so **Send again** makes a new email. A row is written for every event even when its email is turned off, and `skipped_at` then records that nothing was sent. So the same rows are the bell's notices (REQ-23 AC4), and an index on user and ID, newest first, serves its list. |
| orders | Auction, buyer, seller, final price, fee, seller amount, status, Stripe session, pay by, paid at | One per sold auction. At most one open Stripe session. |
| payment\_events | Stripe event ID, type, processed at | Unique event ID, so a repeated event is processed once (REQ-8 AC2) |
| stripe\_accounts | The Stripe account and mode first used, stopped at | One row at most. A key for another account or mode stops payments from `stopped_at`; the key put back clears it and moves each awaiting order's deadline by its part of the stop (REQ-8 AC10, AC11, BUG-256) |
| ratings | Order, rater, rated user, stars, comment, removed by | One per order and rater |
| admin\_actions | Admin, action, target, reason | Append-only, by the same trigger as log\_entries. Holds account IDs, never names or emails. |
| published\_fingerprints | Auction, final fingerprint, commit SHA, published at | One per closed auction |
| rate\_limits | Key, window start, count | One row for each key, counted with an upsert, so limits hold across API copies with no extra service (REQ-1 AC5, REQ-16 AC2) |
| live\_tickets | Token hash, user, expires at, used at | Single use, one minute |
| worker\_heartbeats | Worker, last seen at | Updated every 10 seconds |
| ops\_runs | Kind (backup, restore test), started at, finished at, result, stored file, overdue reported at | Tells the sweep when a backup or restore test is due (REQ-16 AC7) |

### How the hard parts work

Each part names the requirement it serves.

- **Simultaneous bids (REQ-3, REQ-4).** Every bid locks the auction's row (`with_for_update()`) inside one transaction, so bids on one auction run one at a time and other auctions are unaffected. Time checks use the database clock (`clock_timestamp()`), never a server's, so every copy agrees on the end. The form's client token makes a double click or a retry return the first receipt (REQ-3 AC13, REQ-12 AC2).
- **Price (REQ-3).** `auctions/price.py` is a pure function from the maximums, in order, to the leader and price. It applies the increment table, the earlier-bid tie rule and the leader's cap. `web/lib/verify/` holds the same rule in JavaScript. pytest and Node's test runner both run `tests/vectors/`, which includes the PRD's worked examples (REQ-3 AC14, REQ-10 AC12).
- **Extensions (REQ-4).** A bid accepted within 2 minutes of the end sets the end to 2 minutes after that bid and adds an extended entry to the log, in the same transaction.
- **Opening and closing on time (REQ-4 AC4).** The worker's closer loop runs every 250 ms. It selects scheduled auctions whose start has passed and live auctions whose end has passed, by the database clock, with `FOR UPDATE SKIP LOCKED`, and handles each in its own transaction, only if its status is unchanged. Closing records the winner, reveals the seals, creates the order, inserts the notification rows and issues `NOTIFY`. The loop reads the database, not a schedule, so its first pass after a restart closes anything overdue. Two workers are safe, because `SKIP LOCKED` gives each auction to one of them.
- **Live updates (REQ-5).** FastAPI's own WebSocket example keeps connections in one process [4], so each API copy holds its own sockets plus one LISTEN connection that relays `auction_events` to them. One endpoint, `/ws` on `API_HOST`, accepts only connections whose Origin is `APP_HOST`. The browser sends the lots its page shows, at most 100. For a signed-in bidder the API adds the live lots they have bid on, wherever they are: the 100 ending soonest, which is the cap REQ-21 AC5 names. Each message is the lot's whole current state (price, end time, bid count, status and, from phase 2, the increment at that price, BUG-190), never a change, so a copy sends at most one message for each lot every 200 ms and drops the ones in between. That keeps 50 bids a second from becoming 50,000 messages a second to 1,000 viewers (REQ-16 AC5). A signed-in browser first gets a one-minute ticket through `/api` and sends it as its first message, never in the address. The API then adds that viewer's own status, leading or outbid, to their messages (REQ-5 AC1, AC5). `lib/live.ts` reconnects with backoff, shows "Reconnecting", disables bidding and fetches the current state on return (REQ-5 AC2).
- **Work that survives a restart (REQ-4 AC4, REQ-7 AC3, REQ-17 AC2).** Procrastinate defers a task on its own connection, outside the bid's transaction. So every task's input is a row written in the transaction that causes it: a notification, a closed auction with no published fingerprint, an unchecked photo, an unpaid order. The task is deferred after the commit, and a periodic sweep [27] each minute defers any row still waiting. Every task gives the same result when run twice.
- **Timed work (REQ-7 AC2, REQ-8 AC4, REQ-11 AC3, REQ-16 AC7).** Nothing depends on a schedule being met, because Procrastinate does not defer a periodic task that is more than 10 minutes late [27]. The same sweep looks for what is due instead: orders past their payment deadline, auctions ending within the hour whose email is not yet written, expired invites, a newest backup over 24 hours old and a newest passed restore test over 30 days old. `ops_runs` records each backup and restore test. A worker that was down catches up on its first sweep.
- **Email once (REQ-7 AC3).** The send task claims the notification row by setting `claimed_at` only where it is empty, sends through Postmark, then records `sent_at`. If Postmark refuses, the task clears the claim so a retry can send. A claim older than 10 minutes with no `sent_at` raises an alert and is never resent automatically, so no one gets an email twice.
- **Emails with a link (REQ-1, REQ-11).** Invite, confirmation and reset emails carry a token, and only its hash is stored. So the request writes the `invites` or `account_tokens` row with no token, and the send task makes the token, stores its hash and sends the link. The token is never stored, logged or passed to a task. The link's life counts from the request, not from the send. **Send again** writes a new token row and a new notification. The link opens a front-end page with the token as a query value, and that page posts it to the API in the request's body.
- **Payments (REQ-8).** The winner pays by card through a Stripe Checkout session in a sandbox [12]. An order has at most one open session: **Pay** reuses it, and makes a new one once it has expired. A session ends at the order's deadline or 24 hours after it is made, whichever is sooner, but never under Stripe's 30-minute minimum [46]. None is made after the deadline. One function, `payments.settle`, records a result. It asks Stripe for the session and marks the order Paid only if Stripe says `paid` and the order is still awaiting payment, so it can run any number of times [48]. Three things call it: the webhook's task, the buyer's return from Stripe and the deadline sweep. The webhook on `API_HOST` reads the raw body, verifies Stripe's signature with Stripe's Python library, stores the event ID under a unique index, answers 200 and defers the task [13]. Stripe can deliver an event twice and in any order [13], so a repeated ID is skipped. A sandbox retries a failed delivery only three times over a few hours [13], so the sweep does not trust silence. For each order past its deadline it expires the open session [47], settles, and only then marks the order Unpaid (REQ-8 AC4). A payment made in time counts even if its event never arrived, and no one can pay an Unpaid order. Fees are whole cents, rounded half up (REQ-8 AC3). The Stripe account and mode may not change (REQ-8 AC10): a new key for the same account keeps working, and a key for a different account stops payments, says why, and makes no order Unpaid; when payments restart, each deadline moves by the length of the stop (REQ-8 AC11).
- **Fingerprints (REQ-10, REQ-19).** The founder's formula, option B of D-1. An entry's fingerprint is the SHA-256 of two things joined with nothing between them: the previous entry's fingerprint, as 64 lowercase hex characters, and the canonical JSON of the entry's body. The body is `{lot, seq, kind, data}`, so every entry names its lot. Canonical JSON is unchanged: sorted keys, no spaces, whole numbers only, UTF-8. The first entry's previous fingerprint is 64 zeros. The previous fingerprint is no longer inside the hashed JSON. The file still shows it as `previous`, and the checks compare it with the entry before. `log.entries.add` reads the lot number through the auction's listing, in the transaction that holds the auction's lock. One formula serves every place that hashes: the writer and `checks.py` in `api/app/log/`, `web/lib/verify/`, the failed-check marking in `web/components/verify-result/`, `bin/tamper`, `tests/vectors/` and `tools/verifier/` (REQ-19 AC5). Python computes with `hashlib`. The verifier in `web/lib/verify/` uses Web Crypto, in the browser and under Node in `tools/verifier/`. The vectors include a reason with accented letters, so both sides agree on canonical JSON.
- **The founder's sample (REQ-19 AC3).** `idea/lotline-1268.json` is copied to `tests/vectors/sample-1268.json`. A reader that lives only under the tests, in pytest and in Node's test runner, chains its 19 records from 64 zeros and must reproduce every `hash` and `code`. It writes no formula of its own: in pytest it calls `log.fingerprints.fingerprint(previous, body)`, and in Node the same function of `web/lib/verify/`, with each record's own body, `{bidder, lot, seal, seq, time}`. So the function takes any body, and only the app's log entries pass `{lot, seq, kind, data}`. The app's verifier reads Lotline's own files, not the sample's shape.
- **Changing the formula safely (REQ-19 AC6).** Fingerprints already stored cannot be rewritten: rule 16 of `rules/fastapi.md` forbids it and a trigger refuses it. So the change has no migration. `bin/log-inventory` prints, for the database in `DATABASE_URL`, the number of log entries, closed auctions and published fingerprints. It is run on every environment the founder names before the change ships. If any but development holds a log entry or a published fingerprint, the work stops and the founder is asked. Development is rebuilt by naming a new database in `POD_DATABASE` and loading the sample data again. The change ships before the separate verifier (STR-35) and the public copy (STR-37).
- **Seals and receipt codes (REQ-10).** A seal is the SHA-256 of the maximum in cents, a colon and a 32-byte random salt in hex. The salt is stored encrypted with `SEAL_KEY`, using Fernet [41], until the close, when a reveal entry publishes each maximum and salt. The receipt code is the bid's number, a hyphen and the first 12 characters of its entry's fingerprint (REQ-10 AC6, REQ-19 AC4).
- **The saved log (REQ-10 AC5, REQ-20).** **Save log** downloads one JSON file: `lot`, `title`, `status` (the status word), `saved_at`, `start`, `price`, `winner`, the public copy's address and `entries`, one list in log order. Money is in cents. `start` is the starting price in every status. `price` is the current price while live and the final price once sold, and is empty while scheduled, unsold or cancelled. Each entry has `lot`, `seq`, `kind`, `data`, `previous` and `hash`. A bid's `data` keeps the sample's names `bidder`, `time` and `seal`, with the bid's number as `bid`, and a bid entry also carries its `code`, which is worked out when the file is made and is neither stored nor hashed. There is no `step` and no true-or-false `closed` (D-2). The checks fail, and name the entry, when an entry's `lot` differs from the file's, when a `code` does not match its bid number and fingerprint, when `start` differs from the opened entry's, and when a closed file's `price` differs from the result (REQ-19 AC2, REQ-20 AC3). The whole file is read in one `REPEATABLE READ` transaction, which sees one snapshot of the data [66], so its status, price and entries agree (REQ-20 AC5, BUG-184). The same goes for each page of the log and its bid count (BUG-97).
- **Publishing (REQ-10 AC7).** A task commits each closed auction's final fingerprint and log to the public repository through GitHub's contents API [42]. It first asks whether the file exists and does nothing if it does. The worker defers the task as soon as the close's transaction commits, as it does the emails, and the sweep remains the backstop. The result page shows the final fingerprint beside **Compare with the public copy**.
- **Sign-in (REQ-1).** Sessions live on the server: a random 32-byte token in an HttpOnly, Secure, SameSite=Lax cookie on `APP_HOST`, with only its hash stored. Every call reaches the API through the front end's `/api` path, so the cookie stays first-party and the API allows no cross-origin requests. Passwords are hashed with Argon2 through pwdlib, and a sign-in for an unknown email still checks a dummy hash, so timing does not show which emails have accounts [18] (REQ-1 AC6). Every state-changing call must carry an `Origin` of `APP_HOST`, and a signed-in one also carries a token bound to its session with `CSRF_SECRET`, in an `X-CSRF-Token` header. This is OWASP's signed double-submit pattern with Origin checking [37]. The Stripe webhook is exempt and checks Stripe's signature [13].
- **Photos (REQ-2).** The API checks the stated type and size, then signs an upload URL for the private bucket. The signature covers the content type, and R2 cannot take form uploads with a size policy [38], so a task checks the stored file's real size and type, deletes anything outside the limits, and makes WebP copies 400, 800 and 1,600 pixels wide with Pillow (HEIC through pillow-heif). It writes them, without the camera's location data, to the public bucket. The front end shows those copies as they are and does not resize images itself.
- **Search (REQ-6, REQ-16 AC4).** A stored, generated `tsvector` column over title, description, category and location, with a GIN index [26]. A search that is a number also matches the lot number. Filters and sorts use ordinary indexes, and results come 24 to a page.
- **Privacy (REQ-10 AC2, REQ-15).** Logs hold bidder numbers only. Who is leading is not published while an auction is live. Deleting an account clears the user's personal fields and the links from `auction_bidders`, and leaves every log entry untouched. It also leaves no stored row that ties one of the person's bidder numbers to their account (REQ-15 AC3): their orders point to one shared "Deleted user" row and keep their amounts, the ratings they wrote lose their writer, and their notification rows are deleted. A test joins every table to the deleted account's old ID and must find nothing. An admin's reason for removing a listing goes only into the admin log, and the public log says "Removed by an admin" (REQ-11 AC4). Who wrote a rating is sent only to admins (REQ-9 AC2).
- **Reporting a refused bid (REQ-18).** Rule 14 of `rules/nextjs.md` gives the browser three settings and no others, so the support address does not come through them. The API adds `support_email`, from `SUPPORT_EMAIL`, to every 4xx answer of `POST /api/auctions/{id}/bids` except 401: the auction's own refusals, the checks for a confirmed email and a suspended account, and a body or token the endpoint will not take. An ended session (401) is not a refusal and carries none. No answer from any other endpoint carries the address. The checks for a confirmed email and a suspended account are shared with other endpoints, so the address is not theirs to add. The error handlers in `app/main.py` already build every error answer through one function, `refusal`, and that function adds the address when the request is that endpoint's and the status fits. The bid form keeps the whole answer, code, message and address, and the time it arrived. `components/report-refusal/` shows the address as text and a **Report a problem** link. The link is a `mailto:` address whose subject and body are each percent-encoded, with line breaks as `%0D%0A` [65]. It holds the lot number and title, the time and the message shown, and never the maximum. The shared "That didn't go through. Try again." message and the panels that replace the bid form show no report.
- **Live prices on every page (REQ-5 AC1, REQ-21).** Every component that shows a lot's price, bid count, status or time left reads them through `withLive` in `lib/live.ts`: cards, the banner, the lot, the bid review, the receipt, the refusal screens, Watchlist, My bids, My listings and a profile's listings. While the connection is down each marks its price as the last known one (REQ-5 AC2). Watchlist, My bids, My listings and a profile's listings show 24 lots a page with `components/pager/`, so no page follows more than 24 lots and the banner's three. Their four endpoints gain `page` and `total`, and a profile's listings gain `ends_at`. Without `page` each answers as before, with every lot, for one release (REQ-21 AC3, REQ-31).
- **The bell (REQ-23).** The notices are the user's own `notifications` rows of the auction kinds: outbid, ending soon, won, lost, sold, unsold and order unpaid, then payment received and listing removed once STR-44 and STR-48 add those kinds. Each kind in `app/notify/messages/` says whether the bell lists it, so a new email kind cannot be forgotten. Invite, confirmation and reset rows are never listed. `app/notify/notices.py` holds the one query: the 20 newest by ID, each resolved to its lot through the subject its email reads. `GET /api/notices` returns them with `has_new`, which is true when a row of a kind the bell lists is newer than `users.notices_seen_id`. Opening the panel posts the newest ID it showed to `POST /api/notices/seen`, which only ever moves `notices_seen_id` forward and never past the user's own newest row of a listed kind. Both use the filter of that one query, so a confirmation or reset row, which the bell never lists, cannot light the dot or keep it lit (REQ-23 AC6). Such a row still issues the `NOTIFY` below; the page loads the list again and nothing changes. A row inserted after the list was read has a higher ID, so it stays new however the two calls race, and rows older than the 20 shown count as seen. Arrival uses the connection every signed-in page already holds: both places that insert a notification row, `notify.queue.add` and the sweep in `notify.due`, issue `NOTIFY user_notices` with the user's ID in the same transaction. Each API copy's LISTEN connection hears it at the commit [25] and sends `{"notices": true}` to that user's ticketed pages, which then load the list again. A page also loads it when its tab regains focus and once a minute, which covers a dropped connection and meets the minute REQ-23 AC9 allows for sellers, watchers, payments and removals.
- **Bid history in the lot (REQ-24).** The lot dialog shows `components/bid-log/` in its right column, after the countdown and before the increment and the bid form, in the same order in the page's markup at every width. `GET /api/auctions/{id}/log` gains `only=bids`: bid entries only, four a page, paged by `before` as now, each with its revealed maximum once the auction has closed. The list loads its first page again when the lot's live bid count or status changes, so a new bid shows within a second and a close shows the maximums.
- **Verify a bid's closed auctions (REQ-25).** `GET /api/lots` gains the sort `recently_closed`, by closing time, newest first, then auction ID, and an optional `status` filter. Both are accepted only with `show=closed`. `status` is a list: one request repeats it for each status wanted, and the answer is one list across them. The card gains `closed_at`. The Verify a bid page sends one request, `show=closed&sort=recently_closed&status=sold&status=unsold`, and gets sold and unsold lots together, newest first, 24 a page (REQ-25 AC1). FastAPI reads a repeated query value as a list and writes it into the schema as one [68], so the generated client types the two words and `bin/api-compat` sees them as accepted values, and selecting one opens `components/verify-result/` in a dialog on that page. No new address is added.
- **Time left (REQ-13 AC3, REQ-26).** `formatTimeLeft` in `lib/format.ts` is the one place: `2d 4h` for a day or more, `02h 25m 37s` under a day with two digits for each part, `12m 30s` under an hour and `45s` under a minute. `components/countdown/` already draws every second by the server's clock. Countdowns use fixed-width digits and do not wrap at 390 pixels.
- **The home page as the founder drew it (REQ-27 to REQ-29).** These are changes to existing components: `featured-banner/`, `catalog-controls/`, `catalog/`, `lot-card/`, `listing-form/`, `site-header/`, `search-box/`, `site-menu/`, `icon/` and `lib/features/`. Every new colour, type size, radius and shadow is a variable in `styles/tokens.css` with a light and a dark value, as rule 13 of `rules/nextjs.md` requires: the banner's dark overlay, the translucent circles and their light outline, the 22-pixel figures, the 28-pixel wordmark and the grey chip. The banner's photo now fills the banner, so its `<img>` names the banner's full width in `sizes` and the browser takes the 1,600-pixel copy the API already sends: no API change. The banner's height is a minimum, so a long title or the error message makes it taller. The sort menu is a native `<select>` styled as a pill. **Filters** opens the existing fields in a panel hung from the button at every width, as `#b-filter-error` draws it: it spans the content width at 740 pixels and below, and the two prices stack at 670 and below. Escape closes it (REQ-14 AC5), and the address keeps every filter as now. The "/" key is one listener on the document that ignores the key inside a field or with a modifier key held. Primary buttons keep dark text (D-12).
- **Categories (REQ-28 AC6).** The one list is `Category` in `api/app/schemas/listings.py`. The sample data reads it. The front end keeps one constant, which the compiler checks against the generated type of the API's answers, and the Sell form and the category chips both read that constant, never a list of their own. For one release the API also accepts the ten old names wherever it took them, on a listing's writes and in the browse filter, and maps each to its new name, as REQ-31 requires. Answers give new names only.
- **Compatible endpoints (REQ-31).** `bin/api-compat` compares `api/openapi.json` with the same file at the newest `release-*` tag, which `./release` makes for each release. GitHub's checkout brings one commit and no tags [63], so the script fetches those tags itself, with `git fetch origin 'refs/tags/release-*:refs/tags/release-*'` [61]. It picks the newest by version order, the first line of `git tag --list 'release-*' --sort=-v:refname` [67], so `release-2027-01-05-10` counts as newer than `release-2027-01-05-9`. That tag is the baseline. Three outcomes follow, and only the first passes without comparing:
  - The fetch succeeds and no `release-*` tag exists: the check says so and passes.
  - The fetch fails: the check fails and says the baseline could not be fetched. It never treats a failed fetch as "no release yet".
  - The baseline tag has no `api/openapi.json`: the check fails.

  After resolving references it fails on a removed path, method or success status, a response field removed or no longer always present, a changed field type, a value removed from a response's list or from a request's accepted values, a request field or query value newly required, and a tightened request limit. A deliberate break is a line in `api/compat-exceptions.txt` with four parts, separated by tabs: the baseline tag the break is measured from, the method and path, the change, and the reason. The next release has no name while the pull request is open, because `./release` names a tag only when it merges, so the line names the release before it instead. The check honours a line only while its tag is the newest `release-*` tag, which is exactly until the next release is tagged. A line that names any other tag excuses nothing, and the check prints it as stale, for a later pull request to delete. Before the first release tag there is no baseline, so no line is needed. A reviewer approves each new line in the same pull request. The check reads the schema, not behaviour, so the rule beside it is: change what an endpoint does only behind a new field or a new endpoint, and keep the old one for one release.

### Production practices

- **Configuration and secrets.** `api/app/settings.py` loads settings with pydantic-settings [17] and stops the API and the worker from starting when a required one is missing or empty, or when `SEAL_KEY` is not a Fernet key. `web/lib/env.ts`, called from `instrumentation.ts` [31], does the same for the front end. Neither has a placeholder value. The required settings are `APP_HOST`, `API_HOST`, `MAIL_FROM`, `SUPPORT_EMAIL`, `ADMIN_EMAIL`, `POSTMARK_API_TOKEN`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`, `R2_PUBLIC_BUCKET`, `R2_PUBLIC_BASE_URL`, `SENTRY_DSN_API`, `SENTRY_DSN_WEB`, `FINGERPRINT_REPO`, `FINGERPRINT_REPO_TOKEN`, `DATABASE_URL`, `API_INTERNAL_URL`, `SEAL_KEY`, `CSRF_SECRET` and `RELEASE_COMMIT`. The front end reads its settings when a request arrives, never through `NEXT_PUBLIC_` names, so one build serves staging and production [31]. The browser needs three of them: `API_HOST` for live updates, `SENTRY_DSN_WEB` and `RELEASE_COMMIT`. None is a secret. The root layout, rendered for each request, writes them as `data-` attributes on `<html>`, and `lib/public-env.ts` reads them there. `instrumentation-client.ts` runs after the document loads and before React starts [53], so it reads the DSN the same way. `lib/env.ts` imports `server-only`, so the build fails if browser code imports it [56]. No real value is in the repository: `checks/env.sh` holds made-up ones for the check scripts only. There is no deploy config, because there is no host: `docs/deploy.md` lists each setting and which process needs it.
- **Errors, logging and monitoring.** Sentry's Python SDK, version 3, reports errors from the API and the worker [40][51], and `@sentry/nextjs` reports them from the front end's server and the browser [39]. Both now collect request bodies, cookies, headers and IP addresses unless told not to [49][50], and a bid's body holds a maximum. So `api/app/observability.py` starts Sentry with `data_collection` set to `user_info: False`, `cookies: {"mode": "off"}`, `http_bodies: []`, `stack_frame_variables: False` and a request-header allowlist of `content-type` and `user-agent` [49]. The front end sets `dataCollection` to `userInfo: false`, `cookies: false`, `httpBodies: []`, `urlQueryParams: false` and the same header allowlist [50]. The user ID is the only user field, and the code sets it. Sentry always records a request's address [49], so no token or personal value is ever in an address the API receives. A test in each app raises an error on a request that carries a maximum, a password, a cookie and a link token, and checks that none of them is in the event. A Sentry alert rule emails the team within 5 minutes (REQ-16 AC9); `docs/deploy.md` gives the rule. Logs go to standard output as one JSON object a line, with a request ID and the user ID and no email, name, token or maximum. That holds for the front end's server too: `web/lib/log.ts` and `onRequestError` add the signed-in user's ID, and `logLine` replaces text shaped like an email address with "[email]" (REQ-16 AC9, BUG-195). `/healthz` on the front end answers when it can serve. `/healthz` on the API also checks the database. `/healthz/worker` on the API fails when the worker's heartbeat is over 30 seconds old, and the API reports that to Sentry too. Healthy means exactly 200: `bin/live-check` reads each status code and refuses a redirect (BUG-196), and `docs/deploy.md` tells the founder's deployment to do the same.
- **Data: migrations.** Alembic holds two branches. The app's revisions live in `api/alembic/versions/` and carry the label `app`. Procrastinate's own carry the label `procrastinate` and are read from the installed package [28]. With two heads, `alembic upgrade head` fails, so every command names its target [44]. A first install runs `alembic upgrade heads`, and a release runs `alembic upgrade app@head`. Every `app` revision has a working downgrade (REQ-16 AC7). `checks/test` proves it on a fresh database: `alembic upgrade app@head`, `alembic downgrade base`, `alembic upgrade heads`, then `alembic current --check-heads` [24]. Every change adds before it removes, so the previous release still runs on the new schema.
- **Data: phase 2's migrations.** Two revisions on the `app` branch, each with a working downgrade. The bell's adds `users.notices_seen_id` and the index on `notifications`, and its downgrade drops both. The category revision copies every listing's category into `listing_category_before`, then maps the ten old names to the seven new ones as the PRD's "Categories" assumption says. Its downgrade puts back the copied name wherever the category is still the one the upgrade gave. A listing made or recategorised since is mapped back by the reverse table (Design to Furniture, Music to Audio, Other to Other, and Fashion to Other, which had no old name), so a seller's later choice is not undone. The search column is generated, so it follows. The next release stops accepting old names, and the one after it drops the copy table. The new fingerprint formula has no revision: see Changing the formula safely.
- **Data: Procrastinate's migrations.** These cannot be downgraded: each one's downgrade raises an error [45]. They are the one exception to REQ-16 AC7 and are undone by restoring a backup. A change of Procrastinate's version is therefore a release of its own, in four steps: `bin/backup`, its `pre` revisions, the deploy, its `post` revisions [28]. `api/alembic/procrastinate-head.txt` names Procrastinate's newest revision, and `bin/rules` fails when it is out of date. `./release` takes its backup, as it does before every release that changes a file.
- **Data: backup and restore.** A task writes a `pg_dump` to the private bucket once the newest is 24 hours old, and keeps the latest 30. Once the last passed restore test is 30 days old, a task restores the latest dump into a temporary database, runs the verifier's checks on every closed auction and drops it. Both are due checks in the sweep, not schedules, so a worker that was down still runs them. The sweep alerts when the newest backup is over 26 hours old or the last passed restore test is over 35 days old. `./release merge` takes a backup before every release that changes any file, waits until it is stored, and does not merge if it fails (REQ-32). `release.migrations=**/*` in `release.config` does this: `./release` compares the last release's tag with `main` under that pattern, and git's manual gives `**/` before a name as matching in every folder [62]. A release that changes no file takes none.
- **Security.** Server-side sessions, Argon2 hashes, Origin and CSRF checks, as under Sign-in. Every endpoint on a user's private data depends on `current_user` and filters by it, and every admin route depends on `require_admin` (REQ-16 AC1). The endpoints with no signed-in user sit on routers named `public` and return only what the PRD's privacy table gives everyone. No admin code can write a bid (REQ-11 AC2). Both notice endpoints depend on `current_user` and filter by it, and `NOTIFY user_notices` carries a user ID and nothing else. The support address reaches a browser only in a bid's refusal. Pydantic models check input against the PRD's limits. `proxy.ts` sets a Content Security Policy with a fresh nonce for each request [33], plus HSTS, `nosniff` and a referrer policy. Dependabot opens weekly updates for the `uv` and `npm` ecosystems [43]. pip-audit, npm audit and Ruff's security rules run on every change (REQ-16 AC3), beside the kit's secrets scan.
- **Tests.** pytest, with FastAPI's async client pattern [20] against a real PostgreSQL, covers the rules, every endpoint, every permission and cross-account probe (REQ-17 AC6), and each task run twice with Procrastinate's in-memory connector [29]. One test walks the app's routes and fails when a route has neither an access check nor a `public` router. Integration tests pin the JSON shape of the public bid log, which the verifier depends on. Concurrency tests fire parallel bids at the database (REQ-17 AC1). Node's test runner covers `web/lib/` and the shared vectors. Playwright runs the journeys in Chromium against both apps [35]. CI runs all of these, lint, types and the scans on every pull request. `checks/types` also runs `bin/api-compat`. Its own tests, in `api/tests/test_scripts.py`, use made-up schemas in a scratch repository for each kind of break, an addition, an exception, a stale exception, the case with no release tag, a fetch that fails, a baseline tag with no schema, and two tags that sort differently by name and by version (REQ-31 AC3). The same file holds the backup tests of REQ-32. They read the pattern from `release.config` and run, in a scratch repository, the comparison `./release` makes, `git diff --quiet <last release> <main> -- ':(top,glob)<pattern>'`. It must find a change when a release changes only `web/`, only `api/alembic/`, only a file in the top folder or only a file whose name starts with a dot, and none when the two trees are the same. One more test checks that `bin/backup` exits with an error when the dump is not stored. `./release` itself is a kit file, so no project test runs it: that it stops before merging when the backup command fails is the kit's own behaviour. The founder's sample must give 19 of 19 in pytest and in Node (REQ-19 AC3). The k6 load tests and the other proof tests in `proof/` run before launch, not on every pull request, and write their scripts' results to `proof/results/`, failures included (D-16). The load test sends 50 bids a second for the 60 seconds before the end time as it stands when the load starts, counts accepted bids and refusals apart and reports both times (REQ-17 AC7). The probes try another user's drafts, unpublished photos, orders, email and settings and every change, and leave public listings readable (REQ-17 AC6). The restore test takes the newest nightly backup, at most 24 hours old, and verifies every auction's log: the chains of live, scheduled and cancelled lots and the results of closed ones (REQ-17 AC9). `proof/` runs a web security scan with OWASP ZAP for REQ-17 AC11.
- **Deploy and rollback.** The repository ships no deploy settings. `docs/deploy.md` gives the steps for a standard host. The first deploy runs `alembic upgrade heads` and then `uv run python -m app.seed --name "<display name>"`. The seed creates the first admin from `ADMIN_EMAIL`, with a confirmed email and no password, and is safe to run twice. That admin chooses **Forgot password** on the sign-in page and sets a password from the emailed link (REQ-1 AC4). Without this step nobody could invite anyone. Every later release: build the front end (`next build`, with `RELEASE_COMMIT`) and the API, run `alembic upgrade app@head`, start new copies of the front end (`next start`) and the API (`fastapi run`, one process a copy [21]), send them traffic once `/healthz` passes, then stop the old copies and restart the worker (`python -m app.worker`). Its closer loop catches anything that came due meanwhile. All three run the same commit. `RELEASE_COMMIT` is the front end's deployment ID, so a browser holding an older release's page reloads instead of failing [31]. Rolling back starts the previous build of all three and leaves the database as it is (REQ-16 AC8). That is safe because each release's schema still serves the one before it, and from phase 2 each release's API still serves the front end before it, which `bin/api-compat` checks (REQ-31).
- **Before launch (REQ-16 AC11, D-18).** `bin/verify-all` runs the separate verifier over the saved log of every closed auction of the deployment it is pointed at, prints pass or fail for each and fails if any fails. It arrives with the separate verifier (STR-35). `docs/deploy.md` gains a launch checklist of four items for the founder to sign: no proof test fails, `bin/verify-all` passes, staging and production are kept apart, and the deployment is set up for 99.5% uptime.

Nothing in the guide's list is left out.

### Phase 2: what changes

One line for each item, with where the detail is. It adds nothing that runs: no service, queue or dependency.

| Item | API and data | Front end | Scripts and tools |
| --- | --- | --- | --- |
| REQ-18 Report a refused bid | Bid refusals carry `support_email` | `report-refusal/`, used by the refusal screens and the review's refusal message | none |
| REQ-19 Fingerprints | `app/log/`: the formula, the lot in each body, the checks | `lib/verify/`, the failed-check marking | `bin/tamper`, `tests/vectors/` with the sample, new `bin/log-inventory` |
| REQ-20 Saved log | `start`, `price`, `lot` and `code` in the file, read in one snapshot | `lib/verify/` types and checks | none |
| REQ-21 Live prices | `page` and `total` on four endpoints, `ends_at` on a profile's listings | The four lists follow their lots and page by 24. Receipt and refusal screens follow the lot | none |
| REQ-22 Receipt wording | none | One sentence in `bid-receipt/` | none |
| REQ-23 The bell | `GET /api/notices`, `POST /api/notices/seen`, `NOTIFY user_notices`, `users.notices_seen_id`, one index | `notice-bell/` in the site and admin headers, `lib/live.ts` | none |
| REQ-24 Bid history | `only=bids` on the log endpoint | `lot-dialog/` shows `bid-log/` | none |
| REQ-25 Verify a bid's list | `recently_closed`, `status` and `closed_at` on `GET /api/lots` | The Verify a bid page of STR-36 | none |
| REQ-26 Time left | none | `formatTimeLeft` | none |
| REQ-27 to REQ-29 Home page | The category list and its revision | Banner, catalog controls, chips, cards, header, search, icons, tokens | none |
| REQ-31 Compatibility | `api/compat-exceptions.txt` | none | new `bin/api-compat`, run by `checks/types` |
| REQ-32 Backup | none | none | `release.config`, with its tests in `api/tests/test_scripts.py` |
| REQ-16 AC11 Verify all | none | none | new `bin/verify-all`, with STR-35 |
| BUG-187 to BUG-196 | `increment_cents` in the live message (BUG-190). Ending-soon rows written at the watch or the bid (BUG-192). Bid times checked (BUG-193) | Bid form, review, live provider, verify result, server logs | `bin/live-check` (BUG-196) |
| C-1 to C-3 | Within STR-36, STR-37 and STR-51, as the PRD now words REQ-10 AC6, REQ-10 AC7 and REQ-15 AC3 | as those stories | as those stories |

Every endpoint change adds to what the API answers or accepts. None removes or renames a field or stops accepting a value, so the first run of `bin/api-compat` has nothing to refuse. The old category names leave the accepted values one release later, through a line in `api/compat-exceptions.txt`.

Order that matters: REQ-19 and REQ-20 ship before STR-35 and STR-37, because a published fingerprint can never be recomputed. REQ-25 and the shield icon of REQ-29 AC4 need STR-36's page. The bell lists payment and removal notices once STR-44 and STR-48 add those kinds.

### Kept departures from `idea/tech-spec.md` (D-21)

The founder keeps each of these as built. None changes what a user sees.

- `app/main.py` also registers the error handlers, where the tech spec had it create the app and include the routers and nothing else. FastAPI registers handlers on the app [59].
- The bid rate limit is counted inside `bidding.place`, in the bid's transaction, where the tech spec had the router check it. The router also defers the outbid email.
- `rate_limits` holds one row for each key, with a window start that is replaced, where the tech spec had one row for each key and minute.
- A call from a signed-out visitor that changes data is checked by its `Origin` alone, because a CSRF token is bound to a session and a visitor has none. The Stripe webhook is exempt and checks Stripe's signature.
- Sample auctions load with `bin/sample-data`, not with the seed, and the first admin's seed needs `--name`.
- `app/worker.py` may catch `Exception`, to report it and keep the closer loop running, and `bin/rules` accepts the comment that marks it. Everywhere else a bare `except` fails.
- The API client is the folder `web/lib/api/`, one wrapper for each resource around the generated client, where the tech spec had one file.

## Baseline for Story 0

The stories role copies this section into `stories/STR-0.md`. This is a full-stack app, so it covers the web and the back-end baselines. Story 0 delivers the frame below with one page and one endpoint, and no product feature.

- **App.** One repository with `web/`, a Next.js 16.5 app in TypeScript on Node.js 26 LTS [36], and `api/`, a FastAPI app on Python 3.14 managed with uv [22], laid out as `### Code structure` shows. `compose.yaml` runs PostgreSQL 19 for development and tests. `bin/setup` installs uv and Node.js when the computer lacks them, installs both apps' dependencies and Playwright's Chromium, starts the database and runs the migrations. `bin/setup --tools` stops after the dependencies: no database and no Chromium. Both are safe to run twice.
- **The three check scripts.** The kit's workflow runs `checks/test`, `checks/lint` and `checks/types` as three jobs, each on a fresh machine that has only the code. So each script installs what it needs before anything else, and each loads `checks/env.sh`, which sets a made-up value for every required setting. Those values are for the checks only and are not secrets.
- **`checks/test`.** Calls `bin/setup`. Then it runs the migration round trip on a fresh database (`alembic upgrade app@head`, `alembic downgrade base`, `alembic upgrade heads`, `alembic current --check-heads`) and the full suite: `uv run pytest` in `api/`, `node --test` for `web/tests/`, `tests/vectors/` and `tools/verifier/`, and `npm --prefix web run test:e2e` (Playwright). It reads the `Full tests on:` line in `docs/spec.md` every time it runs. When that line says `Full tests on: this computer` and `GITHUB_ACTIONS` is `true`, it skips the slow tests, which here are the Playwright end-to-end tests, and prints "Slow tests skipped on GitHub; they run on this computer before each merge." Only the founder changes that line. It now says `Full tests on: GitHub`, so GitHub runs everything.
- **Full regression for batch QA.** `checks/test`.
- **`checks/lint`.** Calls `bin/setup --tools`. Then `uv run ruff check` and `uv run ruff format --check` in `api/`, `npm --prefix web run lint` (ESLint), `uv run pip-audit`, `npm --prefix web audit --audit-level=high` and `bin/rules`, which runs the rules files' checks. None needs a database.
- **`checks/types`.** Calls `bin/setup --tools`. Then `uv run mypy --strict app` in `api/`, `npm --prefix web run typecheck` (`tsc --noEmit`), and the contract check below. The contract script reads the schema from the app without starting it, so it needs no database.
- **Browser engine.** Chromium only, headless. The PRD asks for automated tests in no other engine. It is set once in `web/playwright.config.ts` from `PLAYWRIGHT_BROWSER` (default `chromium`), and local QA and CI both use it. The config starts the API and the front end before the tests [35]. The project README documents the setting.
- **Back end.** The API contract test: a script writes the API's schema to `api/openapi.json` and regenerates `web/lib/api/generated/` with Hey API [19], and `checks/types` fails when either differs from what is committed. Integration tests pin the JSON shape of the public bid log, which the verifier depends on; they arrive with the story that builds the log. Migrations run in CI through the round trip in `checks/test`, which covers the app's branch only, because Procrastinate's revisions cannot be downgraded [45]. At deploy, the migration step is `alembic upgrade heads` the first time and `alembic upgrade app@head` after that, both written in `docs/deploy.md`. The first app revision carries the branch label `app`. `/healthz` answers on both apps, `/healthz/worker` on the API, and `/version` on both.
- **Settings.** `api/app/settings.py`, `web/lib/env.ts` and `web/lib/public-env.ts` come in this story, with a test that production refuses to start when a required setting is missing (REQ-16 AC10). `.env.example` names every setting with no value.
- **Monitoring.** Sentry starts in all three processes and in the browser, with the collection settings under Errors, logging and monitoring. A test in each app checks that an event carries no request body, cookie, password, token or maximum. Logs are JSON on standard output.
- **Deploy.** No host is chosen, so there is no deploy, no deploy settings and no deploy preview. `docs/deploy.md` starts in this story with the steps under Deploy and rollback, the first-deploy steps and the founder's three setup steps. Three scripts exist for `release.config`:
  - `bin/backup` runs the backup task from the computer that calls it and waits until the dump is in the private bucket. It needs the production `DATABASE_URL` and R2 settings there.
  - `bin/deployed-commit` prints the commit from `https://$API_HOST/version`, which returns `RELEASE_COMMIT`, and fails if the front end reports a different one.
  - `bin/live-check` fails unless `/healthz` on both apps and `/healthz/worker` answer 200 and the newest closed auction passes verification.
- **Updates.** `.github/dependabot.yml` covers `uv` in `api/` and `npm` in `web/`, weekly.
- **Seeds.** `uv run python -m app.seed --name "<display name>"` creates the first admin from `ADMIN_EMAIL`, with a confirmed email and no password. Running it again changes nothing. Sample auctions and `--load-test`, which creates 100,000 listings, come with the stories that need them.
- **Added in phase 2.** Story 0 is built, so these arrive with phase 2's own stories and are not a second Story 0. `checks/types` runs `bin/api-compat` after the contract check (REQ-31). `bin/live-check` counts only an exact 200 as healthy (BUG-196). `./release merge` runs `bin/backup` before every release that changes a file (REQ-32), through `release.migrations=**/*`. `bin/log-inventory` and `bin/verify-all` join `bin/`, and `docs/deploy.md` gains the launch checklist. The README and `docs/deploy.md` say all of this where they describe the checks and a release.

## Assumptions

- The founder chose Medium, with the stack in `idea/tech-spec.md` and no host, on 2026-12-19.
- The founder's tech spec weighed a one-app Rails tier and chose Medium with FastAPI. This spec does not reopen that.
- The founder's deployment runs long-running processes and keeps WebSocket connections open.
- The monthly figures cover outside services only. Hosting is the founder's and is not priced.
- Stripe, Postmark, Cloudflare R2, Sentry and a public GitHub repository are kept from the founder's tech spec, because none is a Render feature.
- Render's features in the tech spec are dropped: preview environments, its recovery to a point in time, generated secrets, its private network, its pre-deploy command and its one-click rollback. Written steps and the five deployment settings above replace them.
- With nightly backups alone, restoring after a lost database can lose up to a day of bids. The founder's database service may add recovery to a point in time.
- The pilot has up to 200 accounts and 200 listings, sends about 5,000 emails a month and keeps 30 nightly backups. The PRD gives no pilot size, and the monthly costs rest on these numbers.
- The monthly restore test uses a temporary database on the production server, so the founder provides no spare database. This needs a database user that may create and drop databases. If the founder's database service forbids that, the test gets its own database and one more setting.
- In Complex, each service backs up its own database from its own worker.
- Photos use two storage buckets where the tech spec has one. A public R2 bucket serves its whole contents [10], and backups hold personal data.
- "Test mode" in the PRD means a Stripe sandbox, the kind Stripe now recommends for new work [12].
- Python stays on 3.14, as the tech spec says, though 3.15.3 is out [5]. Move up once every library the app uses supports 3.15.
- Procrastinate is at 3.12.0 on PyPI [6]. The tech spec's 3.5.3 is out of date.
- Sentry's free plan has one user. A second person receiving alerts needs the Team plan at $29.
- The backup, restore and rollback proof tests (REQ-17 AC9 and AC10) run in a production-like setup made with Docker Compose until the founder has deployed. It is for tests only and is not a deploy setting.
- `Full tests on: GitHub`, from the founder's tech spec, stands until the founder changes it.
- Story counts of 60 and 92 are estimates. They scale the tech spec's 46 and 70 by 17/13, from its 13 requirements to this PRD's 17.
- Capacity figures are estimates until the published load test runs.
- Founder-only settings stay pending until the founder supplies them.

Added with the engineering section:

- The front end passes `/api` calls on from `proxy.ts`, where the tech spec used a rewrite in `next.config.ts`. My understanding is that a `next.config.ts` rewrite's address is fixed when the app is built, so one build could not serve staging and production. The Next.js pages I opened do not say so either way. `proxy.ts` reads the address when a request arrives [32].
- Live updates use one WebSocket address for many lots, where the tech spec had one for each lot. The browse page updates 24 cards and the banner at once (REQ-5 AC1).
- Who is leading is not published while an auction is live, because the PRD does not say it is public. So a signed-in viewer's own status reaches them through a one-minute ticket, where the tech spec fetched it after every bid. At 50 bids a second, that fetch would be hundreds of extra calls a second.
- Live messages are sent at most once every 200 ms for each lot. This is well inside the 1-second target and is checked by the load test.
- The API holds the wording of every error message in the PRD and sends it with a stable code. The front end owns only "That didn't go through. Try again." and "Reconnecting".
- Pages are rendered for each request, with no page cache and no Server Actions. A nonce-based Content Security Policy needs this [33], and it lets a second copy of the front end run with nothing shared [31].
- One database driver, psycopg 3, serves SQLAlchemy's async engine, the LISTEN connection and Procrastinate. SQLAlchemy documents that a `postgresql+psycopg://` address works with its async engine [52].
- The salt is encrypted with Fernet, from the `cryptography` package. The tech spec says "encrypted with `SEAL_KEY`" and names no method.
- The typed API client is generated with Hey API, which FastAPI's docs recommend for TypeScript [19]. The tech spec names no generator.
- Development and tests use PostgreSQL 19, the current release [25], and Node.js 26 LTS [36]. The founder's database should be the same major version, or `compose.yaml` changes to match it.
- GitHub's runner has Docker, which `checks/test` uses to start PostgreSQL. The kit's workflow cannot be given a database service without a kit change.
- The sample record `idea/lotline-1268.json` does not say how its fingerprints were made, so the app keeps its field names and computes fingerprints as this spec says. The sample's own values will not be reproduced. Replaced on 2026-12-23 by D-1, option B: the founder's formula is used, and a test reproduces the sample's values (REQ-19).
- Resized photos are 400, 800 and 1,600 pixels wide, in WebP. The PRD gives no sizes.
- The web security scan for REQ-17 AC11 uses OWASP ZAP. The PRD asks for "a standard web security scan" and names no tool.
- Sentry's upload of source maps needs one more secret at build time, `SENTRY_AUTH_TOKEN` [39]. It is optional: without it, browser errors still arrive, with harder-to-read traces.
- `release.deploy=no`. `./release merge` does not wait for a deploy, because the founder deploys by hand. `bin/backup` needs the production `DATABASE_URL` and R2 settings on the computer that runs `./release merge`.

Added after the second spec-check:

- Procrastinate's own database changes cannot be reversed [45]. This is an exception to REQ-16 AC7 for the founder to accept: they are undone by restoring the backup taken just before. The founder's tech spec picked Procrastinate.
- `release.migrations` is `api/alembic/**`, wider than the tech spec's `api/alembic/versions/*.py`, so that a Procrastinate upgrade also makes `./release` take a backup. Replaced on 2026-12-23 by D-14: it is now `**/*`, every file.
- The Alembic page I opened shows `heads`, `base` and `<branch>@head` [44], but not the round trip's exact order of commands. Story 0 proves the order by running it.
- Payments accept cards only, so Stripe confirms every payment at once.
- The close decides (REQ-8 AC9). The sweep expires the order's open session at the deadline, or on its first run after it if the worker was down, then reads the session from Stripe. A payment Stripe completed before that close counts as paid, however late its event arrives, even when it completed a few minutes past the deadline, because the app makes no refunds. Once the session is expired nobody can pay.
- A Stripe session lasts at least 30 minutes [46]. One made in an order's last half hour is closed by the sweep at the deadline.
- "At least daily" backups means a new one starts within a minute of the newest turning 24 hours old.
- The first admin's display name is given to the seed command, because names cannot be changed later. The seed sends no email: the admin uses **Forgot password**.
- An invite, confirmation or reset link's life counts from the request. If its email goes out late, the link is live for less time.
- Link tokens ride as a query value on a front-end page. The founder's own proxy or host should not log query values.
- Sentry receives no request body, cookie, IP address or query value. Error reports are harder to read as a result.
- `checks/env.sh` holds made-up settings for the three check scripts. No process started by `docs/deploy.md` reads it.
- Files in `web/components/` and `web/lib/` are named in `kebab-case`, as the Next.js docs name theirs [56][57]. The earlier draft used `PascalCase` for components, with no source.
- Both rules files are longer than the ones in the tech spec, which asks to save them "exactly as shown". Every rule of the tech spec is kept. Rules were added for what this spec adds or changes: `proxy.ts`, no Render, link tokens, Sentry's settings and Procrastinate upgrades.
- The tech spec's rule 3 allowed bid, auction and log writes only in `bidding.place` and `closing.close`. Three more functions are named, because scheduling, opening and cancelling an auction also write its row or its log (REQ-10 AC1).
- The tech spec's descriptions of `bin/backup`, `bin/deployed-commit` and `bin/live-check` are in the baseline, with Render's one-off job and `RENDER_GIT_COMMIT` replaced.

Added for phase 2, on 2026-12-23:

- The tier, stack and host are unchanged. The tiers above are kept as the founder saw them on 2026-12-19, and their story counts and build times do not include phase 2.
- Phase 2 is expected to add about 14 stories beside the 11 bugs BUG-187 to BUG-197: 12 to 50 AI hours at 30 minutes to 2 hours each. This is an estimate. The stories role sets the count.
- `release.migrations` is `**/*`, where the founder's phase 2 notes give `**`. Git's manual describes `**` only beside a slash and calls other uses invalid [62], so the documented form is used. It gives what D-14 asks: a backup before every release that changes a file. The backup tests in `api/tests/test_scripts.py`, which pytest runs in `checks/test`, prove it on a scratch repository, including for a file in the top folder and one whose name starts with a dot. I could not run git in this run, so those two cases rest on the manual until the tests run.
- The founder's phase 2 notes list four release tests and place them "in the kit's own tests for `./release` or a scratch repository". The project cannot change or run `./release`, a kit file, so the project's tests cover the pattern and `bin/backup`. That a failed backup stops the merge is line 71 of `./release` and is the kit's to test.
- From now on `./release merge` must run on a computer that has the production `DATABASE_URL` and R2 settings for every release, not only one that changes the database.
- `bin/api-compat` fetches the release tags itself, where the founder's phase 2 notes had `.github/workflows/pod.yml` fetch them. That workflow is a kit file, which only a kit pull request may change. The repository is public, so the fetch needs no token. If it becomes private, the check needs a kit change.
- No release tag may exist yet. I could not list tags in this run. Until one exists the compatibility check passes and says so.
- The compatibility check fails when it cannot reach `origin`, as the founder's phase 2 notes ask ("once one exists, a missing baseline fails"). So `checks/types` needs the network on every run, on GitHub and on a builder's computer.
- A fetch whose pattern matches no tag succeeds. Git's manual does not say so either way [61], and the check tells "no release yet" from a failed fetch by it. The test for the case with no release tag proves it.
- A line of `api/compat-exceptions.txt` names the newest release tag at the time it is written, where the founder's phase 2 notes have it name "the release it may ship in". That release has no name until `./release` tags it at the merge. The effect is the one the notes ask for: the line counts for the next release only.
- A stale line of that file is printed, not refused. Refusing it would fail every open pull request the moment a release is tagged.
- No environment but development holds a bid log or a published fingerprint: the founder has not deployed, and `release.deploy=no`. `bin/log-inventory` checks this before the formula changes instead of assuming it.
- I did not run the founder's sample through the new formula: this run had no shell. The phase 2 notes say all 19 values reproduce, and REQ-19's test proves it before anything else is built on it.
- The bell's notices for sellers, watchers, payments and removals are tested against REQ-23 AC9's minute, not against the 1 second the founder's phase 2 notes test for. The same event usually brings them within a second.
- A new email kind says in `app/notify/messages/` whether the bell lists it. The phase 2 notes keep a list in the bell's query.
- An ended session's answer to a bid (401) carries no support address, because the PRD says it is not a refusal. Every other 4xx answer of the bid endpoint carries it, including ones REQ-18 AC1 does not name, such as a body the endpoint cannot read. No other endpoint's answer carries it, even from the same confirmed-email or suspension check.
- The closed auctions under **Verify a bid** come from one request to `GET /api/lots`, with the `status` filter repeated in it: `status=sold&status=unsold`. The phase 2 notes write it as one comma-separated value, `status=sold,unsold`. The repeated form is the one FastAPI reads as a list and puts in the schema with its allowed words [68]. A comma-separated value would be plain text there, which the generated client and `bin/api-compat` could not check.
- The bell's `has_new`, and the limit on what the panel may mark as seen, count only rows of the kinds the bell lists. The phase 2 notes say "any row". A confirmation or reset email also writes a row for the user, and counting it would leave the red dot on with nothing to open (REQ-23 AC6).
- On a downgrade of the category revision, a listing put in Fashion since the upgrade becomes Other, because Fashion had no old name.
- The old category names are also accepted in the browse filter for one release, not only on writes, because REQ-31 AC1 covers every value the last release accepted.
- `bin/verify-all` checks sold, unsold and cancelled auctions. A cancelled log has no result, so only its chain is checked. It reads the logs from the deployment's public addresses, so it needs no database access.
- The launch checklist is a section of `docs/deploy.md`, not a file of its own.
- The banner test uses an 80-character title, the longest REQ-2 allows. The phase 2 notes say 90.
- The bell's panel is 380 pixels wide from 741 pixels, from the founder's phase 2 notes. The PRD gives its height only.
- The colours and sizes the phase 2 notes write as raw values become variables in `styles/tokens.css`, each with a dark value of ours, as the PRD's "Dark colours" choice says.
- The "/" shortcut cannot be turned off or changed. WCAG's criterion 2.1.4, Level A, asks that a single-character shortcut can be [64]. The PRD asks for neither a switch nor WCAG conformance, so it is built as REQ-29 AC6 says. For the founder: add a switch in Settings later if WCAG Level A matters.
- Both rules files now hold rules the code meets only once phase 2's stories are built: FastAPI rules 4, 22, 25 and 30, and Next.js rules 19, 21 and 23 to 25. Each arrives with its story. Reviewers check them, and `bin/api-compat` checks FastAPI rule 30. None adds a check to `bin/rules`.
- The founder's phase 2 notes say the rules files are unchanged. They are changed, by additions only: to record the kept departures (D-21) where a rule said otherwise, and to make phase 2's new patterns checkable. No rule is removed or renumbered.
- The founder kept the plain `uv run pip-audit` wording in the baseline and in `rules/fastapi.md` on 2026-12-21, though `checks/lint` skips one advisory (BUG-139). Both lines are untouched. This run's additions moved their line numbers.

## Sources

1. Next.js, [Next.js 16.5](https://nextjs.org/blog/next-16-5). 2026-12-02.
2. Next.js, [Upcoming Next.js December Security Release](https://nextjs.org/blog/upcoming-nextjs-security-release-december-2026) (fixes released in 16.5.2). 2026-12-01, updated 2026-12-15.
3. FastAPI, [Release Notes](https://fastapi.tiangolo.com/release-notes/) (0.168.3). 2026-12-17.
4. FastAPI, [WebSockets](https://fastapi.tiangolo.com/advanced/websockets/) (the in-memory example works with a single process). Accessed 2026-12-19.
5. Python, [Downloads](https://www.python.org/downloads/) (3.15.3 on 2026-12-08; 3.14 supported until 2030-10). Accessed 2026-12-19.
6. PyPI, [procrastinate](https://pypi.org/project/procrastinate/) (3.12.0; periodic tasks, retries and locks; looking for maintainers). Accessed 2026-12-19.
7. Postmark, [Pricing](https://postmarkapp.com/pricing) (Basic $15 for 10,000 emails; Free 100 emails a month). No date shown; accessed 2026-12-19.
8. Resend, [Pricing](https://resend.com/pricing). No date shown; accessed 2026-12-19.
9. Cloudflare Docs, [R2 pricing](https://developers.cloudflare.com/r2/pricing/) (10 GB free; $0.0185 per GB from 2027-01-01 for new accounts and from 2027-03-15 for existing ones). Updated 2026-12-15.
10. Cloudflare Docs, [Public buckets](https://developers.cloudflare.com/r2/buckets/public-buckets/). Updated 2026-12-06.
11. Sentry, [Pricing](https://sentry.io/pricing/). No date shown; accessed 2026-12-19.
12. Stripe Docs, [Sandboxes](https://docs.stripe.com/sandboxes). Accessed 2026-12-19.
13. Stripe Docs, [Receive Stripe events in your webhook endpoint](https://docs.stripe.com/webhooks). Accessed 2026-12-19.
14. GitHub, [Pricing](https://github.com/pricing) (public repositories are free). Accessed 2026-12-19.
15. Celery, [Backends and Brokers](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/index.html) (Celery 5.7; RabbitMQ, Redis and Amazon SQS are the stable brokers). 2026-11-05.

Stack sources, for the engineering section and the rules files:

16. FastAPI, [Bigger Applications - Multiple Files](https://fastapi.tiangolo.com/tutorial/bigger-applications/) (`app/main.py`, `dependencies.py`, `routers/`, `internal/`). Accessed 2026-12-19.
17. FastAPI, [Settings and Environment Variables](https://fastapi.tiangolo.com/advanced/settings/) (pydantic-settings). Accessed 2026-12-19.
18. FastAPI, [OAuth2 with Password (and hashing), Bearer with JWT tokens](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) (pwdlib with Argon2; a dummy hash against timing attacks). Accessed 2026-12-19.
19. FastAPI, [Generating SDKs](https://fastapi.tiangolo.com/advanced/generate-clients/) (Hey API for TypeScript clients). Accessed 2026-12-19.
20. FastAPI, [Async Tests](https://fastapi.tiangolo.com/advanced/async-tests/) (`pytest.mark.anyio`, HTTPX `AsyncClient`). Accessed 2026-12-19.
21. FastAPI, [Server Workers](https://fastapi.tiangolo.com/deployment/server-workers/) (`fastapi run`; one process for each container). Accessed 2026-12-19.
22. uv, [Using uv with FastAPI](https://docs.astral.sh/uv/guides/integration/fastapi/) (the same `app/` layout; `uv sync --frozen`). Accessed 2026-12-19.
23. SQLAlchemy, [Asynchronous I/O (asyncio)](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html) (2.0.59; `expire_on_commit=False`, one session for each task, no lazy loading). 2026-12-04.
24. Alembic, [Cookbook](https://alembic.sqlalchemy.org/en/latest/cookbook.html) (1.20.1; the async template; `alembic current --check-heads`). Accessed 2026-12-19.
25. PostgreSQL 19 Documentation, [NOTIFY](https://www.postgresql.org/docs/current/sql-notify.html) (delivered at commit; payload under 8,000 bytes). Accessed 2026-12-19.
26. PostgreSQL 19 Documentation, [Tables and Indexes](https://www.postgresql.org/docs/current/textsearch-tables.html) (a stored generated `tsvector` column with a GIN index). Accessed 2026-12-19.
27. Procrastinate, [Launch a task periodically](https://procrastinate.readthedocs.io/en/stable/howto/advanced/cron.html) (deferred once for each period across workers; a task over 10 minutes late is skipped). Accessed 2026-12-19.
28. Procrastinate, [Migrate the Procrastinate schema](https://procrastinate.readthedocs.io/en/stable/howto/production/migrations.html) (Alembic integration; `pre` and `post` migrations around a deploy). Accessed 2026-12-19.
29. Procrastinate, [Test your code that uses Procrastinate](https://procrastinate.readthedocs.io/en/stable/howto/production/testing.html) (the in-memory connector). Accessed 2026-12-19.
30. Next.js Docs, [Project structure and organization](https://nextjs.org/docs/app/getting-started/project-structure) ("Store project files outside of `app`"; route groups; `proxy.ts`, `instrumentation.ts`, `eslint.config.mjs`). Updated 2026-07-21.
31. Next.js Docs, [How to self-host your Next.js application](https://nextjs.org/docs/app/guides/self-hosting) (settings read at run time; several copies; `deploymentId`; the cache is on each copy's disk). Updated 2026-12-03.
32. Next.js Docs, [proxy.js](https://nextjs.org/docs/app/api-reference/file-conventions/proxy) (runs on Node.js; rewrites to another address). Updated 2026-12-01.
33. Next.js Docs, [How to set a Content Security Policy](https://nextjs.org/docs/app/guides/content-security-policy) (nonces set in `proxy.ts`; pages must render for each request). Updated 2026-11-16.
34. Next.js Docs, [How to use Next.js as a backend for your frontend](https://nextjs.org/docs/app/guides/backend-for-frontend) (passing requests to a back end; uploads straight to storage; shared rate-limit counts). Updated 2026-12-04.
35. Playwright, [Web server](https://playwright.dev/docs/test-webserver) (starting several servers before the tests). Accessed 2026-12-19.
36. Node.js, [Releases](https://nodejs.org/en/about/previous-releases) (v26 "Lithium", v24 and v22 are the LTS lines). Accessed 2026-12-19.
37. OWASP Cheat Sheet Series, [Cross-Site Request Forgery Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) (signed double-submit bound to the session; custom header; Origin check). Accessed 2026-12-19.
38. Cloudflare Docs, [Presigned URLs](https://developers.cloudflare.com/r2/api/s3/presigned-urls/) (GET, HEAD, PUT and DELETE; no form uploads; the content type can be signed; the bucket needs CORS rules). Updated 2026-11-12.
39. Sentry Docs, [Next.js manual setup](https://docs.sentry.io/platforms/javascript/guides/nextjs/manual-setup/) (`instrumentation.ts`, `instrumentation-client.ts`, `global-error.tsx`, `withSentryConfig`). Accessed 2026-12-19.
40. Sentry Docs, [FastAPI](https://docs.sentry.io/platforms/python/integrations/fastapi/) (turned on when `sentry_sdk.init()` runs). Accessed 2026-12-19. What the SDK collects is in [49].
41. cryptography, [Fernet (symmetric encryption)](https://cryptography.io/en/latest/fernet/). Accessed 2026-12-19.
42. GitHub Docs, [REST API endpoints for repository contents](https://docs.github.com/en/rest/repos/contents) (create a file with one commit). Accessed 2026-12-19.
43. GitHub Docs, [Dependabot supported ecosystems and repositories](https://docs.github.com/en/code-security/dependabot/ecosystems-supported-by-dependabot/supported-ecosystems-and-repositories) (`uv` and `npm`). Accessed 2026-12-19.
44. Alembic, [Working with Branches](https://alembic.sqlalchemy.org/en/latest/branches.html) (1.20.1; `upgrade head` fails with several heads; `heads`, `<branch>@head`, branch labels). Accessed 2026-12-19.
45. GitHub, [procrastinate/contrib/alembic/migrations\_utils.py](https://github.com/procrastinate-org/procrastinate/blob/main/procrastinate/contrib/alembic/migrations_utils.py) (`irreversible()` raises an error in each revision's downgrade). Accessed 2026-12-19.
46. Stripe API, [Create a Checkout Session](https://docs.stripe.com/api/checkout/sessions/create) (`expires_at`: 30 minutes to 24 hours after creation, 24 hours by default). Accessed 2026-12-19.
47. Stripe API, [Expire a Checkout Session](https://docs.stripe.com/api/checkout/sessions/expire) (only an `open` session; no one can complete it afterwards). Accessed 2026-12-19.
48. Stripe Docs, [Fulfill orders](https://docs.stripe.com/checkout/fulfillment) (one function, safe to call many times, that retrieves the session and checks `payment_status`; called from the webhook and from the landing page). Accessed 2026-12-19.
49. Sentry Docs, [Data Collected, Python](https://docs.sentry.io/platforms/python/data-management/data-collected/) (SDK 3.x sends headers, cookies, user info and request bodies by default; the `data_collection` option; the request URL is always sent). Accessed 2026-12-19.
50. Sentry Docs, [Data Collected, Next.js](https://docs.sentry.io/platforms/javascript/guides/nextjs/data-management/data-collected/) (the `dataCollection` option: `userInfo`, `cookies`, `httpHeaders`, `httpBodies`, `urlQueryParams`). Accessed 2026-12-19.
51. PyPI, [sentry-sdk](https://pypi.org/project/sentry-sdk/) (3.1.0). 2026-12-10.
52. SQLAlchemy, [PostgreSQL dialects: psycopg](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html#module-sqlalchemy.dialects.postgresql.psycopg) (2.0.59; the same `postgresql+psycopg://` address with `create_async_engine`). 2026-12-04.
53. Next.js Docs, [instrumentation-client.js](https://nextjs.org/docs/app/api-reference/file-conventions/instrumentation-client) (runs after the HTML document is loaded and before React hydration). Updated 2026-07-28.
54. Next.js Docs, [Intercepting Routes](https://nextjs.org/docs/app/api-reference/file-conventions/intercepting-routes) (`(.)folder`; a dialog with a `@slot`; slots and route groups are not segments). Updated 2026-10-14.
55. Next.js Docs, [Font Module](https://nextjs.org/docs/app/api-reference/components/font) (`next/font/local`, a file under `styles/fonts`, the `variable` option). Updated 2026-12-15.
56. Next.js Docs, [Server and Client Components](https://nextjs.org/docs/app/getting-started/server-and-client-components) (server components by default; `server-only` fails the build; example files `like-button.tsx`). Updated 2026-11-25.
57. Next.js Docs, [CSS](https://nextjs.org/docs/app/getting-started/css) (CSS Modules for a component's own styles, named `<name>.module.css`; global CSS imported in the root layout). Updated 2026-12-15.
58. Cloudflare Docs, [Configure CORS](https://developers.cloudflare.com/r2/buckets/cors/) (a browser upload to a presigned URL on another origin needs a CORS policy; example for `PUT` with `Content-Type`). Updated 2026-12-08.
59. FastAPI, [Handling Errors](https://fastapi.tiangolo.com/tutorial/handling-errors/) (custom exception classes with `@app.exception_handler`). Accessed 2026-12-19.
60. FastAPI, [Extra Models](https://fastapi.tiangolo.com/tutorial/extra-models/) (`UserIn` for input and `UserOut` for output). Accessed 2026-12-19.

Phase 2 sources:

61. Git, [git-fetch](https://git-scm.com/docs/git-fetch) (2.98.0; a refspec may hold one `*` on each side; `--tags` fetches every tag). 2026-12-21.
62. Git, [gitglossary: pathspec](https://git-scm.com/docs/gitglossary) (2.98.0; the `top` and `glob` magic words; a leading `**/` matches in all directories; other consecutive asterisks are invalid). 2026-12-21.
63. GitHub, [actions/checkout](https://github.com/actions/checkout) (v7; `fetch-depth` defaults to 1 and `fetch-tags` to false). Accessed 2026-12-23. The kit pins v6.0.3.
64. W3C, [Understanding Success Criterion 2.1.4: Character Key Shortcuts](https://www.w3.org/WAI/WCAG22/Understanding/character-key-shortcuts.html) (Level A; a shortcut of one printable character must be able to be turned off or remapped, unless it works only on focus). Updated 2026-10-04.
65. IETF, [RFC 6068: The 'mailto' URI Scheme](https://www.rfc-editor.org/rfc/rfc6068) (subject and body are percent-encoded; line breaks in the body are `%0D%0A`). 2010-10.
66. PostgreSQL 19 Documentation, [Transaction Isolation](https://www.postgresql.org/docs/current/transaction-iso.html) (a repeatable read transaction sees a snapshot as of its first statement; a read-only one never has a serialization conflict). Accessed 2026-12-23.
67. Git, [git-tag](https://git-scm.com/docs/git-tag) (page last updated in 2.55.0; `--sort=version:refname`, or `v:refname`, treats tag names as versions, and a leading `-` sorts descending). 2026-06-29.
68. FastAPI, [Query Parameters and String Validations](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/) ("Query parameter list / multiple values": a parameter declared as a list with `Query()` takes `?q=foo&q=bar`; a typed list has its contents checked and documented, and the API docs allow multiple values). No date shown; accessed 2026-12-23.
