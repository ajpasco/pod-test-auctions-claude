# Tech spec: Lotline

Chosen tier: Medium

Chosen stack: Next.js front end, FastAPI (Python) API, PostgreSQL

Chosen host: none yet

This is the first run: the tiers and picks for the founder to choose from. The engineering section, the rules files, the release keys and the baseline for Story 0 are written on the second run, for the tier the founder picks.

Numbers in square brackets point to `## Sources`.

## What the PRD asks for

- **Users.** Bidders, sellers, admins and signed-out visitors. The app is invite-only, for users in the United States.
- **Data.** Accounts, listings with 1 to 8 photos, bids, a public bid log per auction that is never changed, orders, ratings and an admin log.
- **Hard parts.** Simultaneous bids (REQ-3), closes that happen once and on time (REQ-4), live updates within 1 second (REQ-5), payment events recorded once (REQ-8), emails sent once (REQ-7) and results anyone can check (REQ-10).
- **Targets.** 1,000 people watching one auction at 50 bids a second (REQ-16 AC5). A bid answered within 500 ms and a page loaded within 2 seconds, for 95% of requests (REQ-16 AC4). Search within 1 second across 100,000 listings (REQ-16 AC4). Deploys without downtime and a rollback within 10 minutes (REQ-16 AC8). Backups at least daily (REQ-16 AC7).
- **Founder's picks.** Next.js front end, FastAPI (Python) API and PostgreSQL, from `idea/tech-spec.md`. No host: the founder handles deployment.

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
| Background jobs | Procrastinate 3.12, with its queue in PostgreSQL [6] | The founder's tech spec picks it. It runs timed tasks with locks and needs no extra service. Its project page asks for more maintainers [6], a risk to watch. | $0 | Celery or arq, each of which needs a separate broker, such as Redis [15] |

The tech spec's other tools all carry over unchanged and are written up on the second run:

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

Backups with no host: the worker writes a database dump to private storage every night and keeps the latest 30. A monthly task restores the latest dump into a temporary database on the same server, checks every auction log and drops it. No spare database is needed. A managed database's own recovery features are extra and are not relied on.

### Founder-only settings

Only the founder knows these values. Production refuses to start until each is set.

- `APP_HOST`: the front end's domain.
- `API_HOST`: the API's public domain, used for live updates and Stripe's webhooks.
- `MAIL_FROM` and `SUPPORT_EMAIL`: the sender and support addresses. Postmark needs the sender's domain verified.
- `ADMIN_EMAIL`: the first admin's email.
- `POSTMARK_API_TOKEN`.
- `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`, from a Stripe sandbox.
- `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET` (private: uploads and backups), `R2_PUBLIC_BUCKET` and `R2_PUBLIC_BASE_URL` (public: the photos shown on pages).
- `SENTRY_DSN_API` and `SENTRY_DSN_WEB`.
- `FINGERPRINT_REPO` (owner/name) and `FINGERPRINT_REPO_TOKEN`.

The founder's deployment also sets four values that Render would have supplied. Production refuses to start without them too.

- `DATABASE_URL`: the PostgreSQL database. The monthly restore test uses the same server, so it needs no setting of its own.
- `API_INTERNAL_URL`: where the front end reaches the API.
- `SEAL_KEY`: a random secret that protects sealed maximums until the close.
- `CSRF_SECRET`: a random secret for form protection.

## Assumptions

- Medium is the tier the founder's tech spec names. The founder confirms it at the tier stop.
- The founder's tech spec weighed a one-app Rails tier and chose Medium with FastAPI. This spec does not reopen that.
- The founder's deployment runs long-running processes and keeps WebSocket connections open.
- The monthly figures cover outside services only. Hosting is the founder's and is not priced.
- Stripe, Postmark, Cloudflare R2, Sentry and a public GitHub repository are kept from the founder's tech spec, because none is a Render feature.
- Render's features in the tech spec are dropped: preview environments, its recovery to a point in time, generated secrets, its private network, its pre-deploy command and its one-click rollback. Written steps and the four deployment settings above replace them.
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
