role: final-review
story: product
provider: codex
model: gpt-6.3-astra
effort: high
sandbox: read
started: 2026-12-30T21:54:28Z
finished: 2026-12-30T22:08:09Z
exit: 0
commit: b18156a4ea2265e4916883811200bf1c4c688e0a
tokens: input=6851488 cached=6625339 cache_write=0 output=37589
turns: 1
cost_usd: 5.96
verdict: changes
commits:
tests:
screenshots:
---
Conflicts: none

# Final product review — Lotline

Commit: b18156a4ea2265e4916883811200bf1c4c688e0a

The worktree's HEAD and `main` resolve to this commit. The review used the trusted PRD, mockup, chosen Medium specification, FastAPI and Next.js rules, stories and review guides. The trusted snapshot contains no separate design or feature files.

The verdict is **changes**. The most important outstanding problems concern information shown while bidding, the founder's final-hour notification decision, the production health check, and the approved logging and load-test rules.

This was a read-only review. No browser, server, installation, test, deployment or external service was started. Existing test reports are identified where they supply evidence.

## Broken and partly kept promises and decisions, worst first

| Priority | Promise or decision | Verdict | Evidence |
| --- | --- | --- | --- |
| Critical | Test-mode payments only | partly | `api/app/payments/account.py:31-45,58-82` accepts the first account in either mode. `api/app/settings.py:95-96` requires a key but does not require test mode. |
| Critical | Live bidding information on every open page | partly | P75, P92. `web/components/lot-dialog/lot-dialog.tsx:63-65,110-114` passes the original lot to bidding. The review uses its original price and end. |
| Critical | The approved leader warning | broken | `web/components/bid-review/bid-review.tsx:78-83` still says the old maximum is holding the price down. PRD lines 296-300 and 875 expressly remove that claim. |
| Critical | Ending-soon email even for a late watch | broken | P6, P94. `api/app/listings/watches.py:27-37` writes no notification. `api/app/notify/due.py:37-46` excludes ended lots. |
| Critical | Live increment at the current price | broken | P75. `api/app/live/state.py:30-35,126-133` and `web/lib/live.ts:105-112` omit the increment. |
| Critical | Admin's current price, bid count and removal warning | partly | P92. `web/components/admin-listings/admin-listings.tsx:58-82,105-109` uses the page's original answer. |
| Critical | Bid controls change when a scheduled lot opens | partly | P92. `web/components/bid-panel/bid-panel.tsx:69-70` uses the original scheduled status. |
| High | The founder refused an exception for auction writes in the search load data | broken | P13. `api/app/seed/load_test.py:98-124` inserts auctions directly. `proof/load/_load.py:280` uses it. |
| High | Both password limits in the message | partly | P114. `api/app/schemas/fields.py:47-50` checks 12–128 but tells the user only the minimum. |
| High | Front-end logs carry the user's ID and mask email-shaped text | partly | P115, P123, P124. `web/instrumentation.ts:14-21`, `web/lib/log.ts:9-28`. |
| High | Only exactly 200 is healthy | partly | P192. `bin/live-check:9-15` accepts other successful responses and redirects. |
| High | The permitted bid range shown to a leader | partly | P120. `web/components/bid-form/bid-form.tsx:81-85` compares one amount and prints another. |
| Medium | One consistent snapshot of a saved log and each log page | broken | P87. `api/app/log/public_log.py:73-98,103-134` issues separate reads without the promised isolation. |
| Medium | Correct bell contents and seen indication on a failed or racing read | partly | P94, P120. `web/components/notice-bell/notice-bell.tsx:39-44,75-80,109-110`. |
| Medium | Bid history stays complete when refreshed or retried | partly | P95. `web/components/bid-log/bid-history.tsx:40-69`. |
| Medium | Cards only in Checkout, including recovery from an incomplete payment | partly | P79. `api/app/payments/checkout.py:44-54,62-79`, `api/app/payments/settle.py:142-152`. |
| Medium | A failed release compatibility check catches every promised break | partly | P100, P131. `bin/api-compat:148-188,205-229` has unchecked cases. |
| Medium | The outbid notice covers a lead shorter than a live update interval | partly | P75. `web/components/live-provider/live-provider.tsx:149-158`. |
| Medium | Production instructions and reset-request limit due before release | partly | P108, P186. `docs/deploy.md:15-17,100-107` covers the host trial but gives no address limit. |
| Medium | The load and operations proofs reject incorrect bid refusals | partly | P181. `proof/load/close.py:109-119`, `proof/operations/_ops.py:228-231`. |
| Medium | Every shared vector and every queued task tested in both required ways | partly | P173, P174. `api/tests/payments/test_payment.py:276-284`, `api/tests/log/test_checks.py:26`. |
| Low or internal | Route-only folders, settings exceptions, exact task and error boundaries, test enforcement and search indexes | partly | P15, P16, P21, P30, P91, P119, P121, P133, P157, P159, P165. Details below. |
| Internal | Automatic check for creation of notification rows outside the notification package | broken | P145. `bin/rules.py:20-52,159-175,256-275` has no corresponding rule. |

## Scorecard

Counts cover numbered promises once each. Founder decisions are recorded separately below so a decision that restates a promise does not inflate an area's counts.

| Area | Kept | Partly | Broken | Not checked | Assessment |
| --- | ---: | ---: | ---: | ---: | --- |
| 1. Architecture | 6 | 1 | 0 | 1 | The chosen processes, database and outside-service boundaries are present. Some durable notifications wait solely for a sweep. |
| 2. Structure | 12 | 4 | 0 | 0 | The main package layout is in place. The load-data writer directly violates a founder ruling. |
| 3. Conventions | 9 | 1 | 0 | 2 | Central formatting, categories and design tokens are present. Environment reading has extra exceptions. |
| 4. Data | 32 | 0 | 0 | 1 | The named tables, constraints and reversible application migrations are present. Historical migration discipline needs separate evidence. |
| 5. The hard parts | 22 | 9 | 1 | 0 | Auction locking and pricing are strong. Live presentation, consistent downloads and some payment and notification cases remain incomplete. |
| 6. Security and privacy | 11 | 3 | 0 | 1 | Access controls and the account-deletion model are present. Production payment mode, logging and the reset-request limit need attention. |
| 7. Errors and logging | 3 | 5 | 0 | 1 | Shared refusal handling works in the main path. Some messages misstate the outcome. External alert delivery is unproven. |
| 8. Tests and checks | 41 | 8 | 1 | 9 | A substantial regression suite has passed. Some promised rejection checks are incomplete or lack evidence of rejection. |
| 9. Running it | 13 | 2 | 0 | 1 | Setup, backup and rollback have recorded runs. The release health command and remaining prelaunch instructions need work. |
| 10. Tools | 7 | 0 | 0 | 0 | The selected application stack, database, job queue and development tools are present. |

## Numbered promises

References to the specification, PRD, rules and stories below mean the trusted snapshot. Code and report references mean the reviewed worktree.

For brevity, `A/` means `api/app/`, `W/` means `web/`, `M` means `api/app/db/models.py`, `F` means the FastAPI rules, and `N` means the Next.js rules.

The following existing reports supply execution evidence.

- Q1 — `.pod/reports/proofs-qa-20261228T213638Z.md:15-33`. The regression at 152163f passed 2,723 pytest cases, 223 and 31 Node cases, and 626 Playwright cases. Lint and types exited successfully. Setup was repeated. The load, restore, deploy and rollback proofs ran.
- Q2 — `.pod/reports/STR-35-qa-20261224T163238Z.md:18-24`. Both readers reproduced all 19 sample fingerprints and receipt codes. The verifier rejected altered cases.
- Q3 — `.pod/reports/STR-58-qa-20261224T041220Z.md:18-24` and `.pod/reports/STR-58-qa-20261224T050316Z.md:18-20`. The compatibility check ran against scratch baselines and a shallow checkout.
- Q4 — `.pod/reports/STR-59-qa-20261227T145035Z.md:15-29`. The release pattern and backup command were exercised, including storage failures.
- Q5 — `.pod/reports/STR-0-qa-20261219T181512Z.md:58-64`. A non-route CSS file was accepted by the route rule.
- Q6 — `proof/results/auctions/20261225T113906Z-0f321eb.md:1-9`, `proof/results/access/20261226T022255Z-27ad8f4.md:1-9`, `proof/results/payments/20261226T004054Z-f067932.md:1-9`, `proof/results/load/20261228T141428Z-25e5847.md:1-9` and `proof/results/operations/20261228T150557Z-d52f19e.md:1-9` record passing runs at their named commits.

A read-only comparison of 152163f with the reviewed commit found only `proof/README.md` changed among `api/`, `web/`, `bin/`, `checks/`, `proof/`, `load/`, `tests/`, `tools/`, `release.config` and `docs/deploy.md`. Q1 therefore supplies relevant execution evidence for the same implementation. It does not prove a production deployment or every negative case.

### 1. Architecture

1. kept — Separate long-running Next.js and FastAPI applications and a Python worker, with no selected host. `web/package.json:9-17`, `A/main.py:71-96`, `A/worker.py:61-77`, `release.config:1`.
2. kept — Browser API calls go through the front end. Direct connections serve live data, R2 uploads and images, Stripe Checkout and browser error reporting. `W/proxy.ts:15-26,30-51`, `W/lib/api/listing-photos.ts:11-22`, `A/payments/checkout.py:61-90`.
3. kept — PostgreSQL carries application data, search, sessions and the durable queue. `M:29-33,72-81,161-169`, `A/tasks.py:31-37`, `A/db/engine.py:12-24`.
4. kept — Postmark, Stripe, R2 and GitHub calls have separate owners. `A/notify/sending.py:19-67`, `A/payments/settle.py:42-67`, `A/storage.py:1-40`, `A/log/publishing.py:142-202`.
5. kept — Committed auction, session and notice events reach the API's listener. `A/auctions/bidding.py:153-158`, `A/live/listener.py:45-68`, `A/notify/queue.py:52-55`.
6. partly — Durable work is normally written with the triggering change and deferred after commit. Closing returns only the publishing job, and payment settlement through the worker leaves email to the sweep. The promised immediate ending-soon row is absent. `A/auctions/closing.py:89-105`, `A/tasks.py:148-160`, `A/listings/watches.py:27-37`.
7. kept — The minute sweep checks the due work across accounts, listings, logs, notifications, payments and operations. `A/tasks.py:175-192`, `A/ops/due.py:23-35`.
8. not checked — Phase 2 was to add no service, queue or dependency. The present service inventory fits, but no complete before-and-after dependency inventory was established. `docs/spec.md:15,398`, `api/pyproject.toml:6-30`, `web/package.json:18-34`.

### 2. Structure

9. kept — `A/main.py` owns application construction, routers, shared lifecycle and error handlers. `A/main.py:67-98,136-200`.
10. kept — Resource routers and schemas are separate. The health, version and WebSocket paths have the specified placement. `A/main.py:98-136`, `A/routers/health.py:12-36`, `A/routers/live.py:10-16`, `A/routers/bids.py:20-59`.
11. kept — Routers receive their session from dependencies and do not own SQLAlchemy queries. `A/dependencies.py:26-49`, `A/routers/orders.py:15-22`, `api/tests/test_rules.py:15-18,189-202`, Q1.
12. kept — Auction operations and log construction have their area packages. The shared fingerprint function is used for app entries and the test reader. `A/auctions/bidding.py:110-157`, `A/log/fingerprints.py:60-78`, `api/tests/log/test_sample.py:38-55`.
13. partly — Normal auction writes use scheduling, opening, bidding, closing and cancelling. The load seed writes auctions directly. `A/auctions/scheduling.py:19-53`, `A/auctions/opening.py:19-51`, `A/auctions/closing.py:30-105`, `A/auctions/cancelling.py:17-50`, `A/seed/load_test.py:98-124`.
14. kept — The database package contains mapped data, engine and session infrastructure. `A/db/engine.py:1-24`, `M:29-40`, `api/tests/test_rules.py:31,189-202`.
15. partly — Tasks are declared together and call the appropriate packages. The sweep coordinates several packages and the deadline task also queues work. The stronger single-call wording does not describe every task. `A/tasks.py:121-192`.
16. partly — `W/app/` contains the approved route groups, but also page CSS modules outside N1's permitted list. `W/app/(public)/page.tsx:13`, `W/app/(public)/page.module.css:1`, `W/app/(sell)/sell/page.module.css:1`, `W/app/(account)/sign-in/page.module.css:1`.
17. kept — The named dialog slot, intercepted lot route and direct lot address share the lot dialog over the catalog. `W/app/(public)/layout.tsx:5-12`, `W/app/(public)/@dialog/(.)lots/[lot]/page.tsx:1-12`, `W/app/(public)/lots/[lot]/page.tsx:4-15`.
18. kept — Shared UI, feature definitions, formats, messages, live connection, environment and verification code live outside the route tree. `W/app/layout.tsx:6-11`, `W/lib/live.ts:1-28`, `W/lib/format.ts:1-39`, `W/lib/messages.ts:1-8`.
19. kept — API wrappers use the generated client. The generator checks both committed outputs. `W/lib/api/bids.ts:1-34`, `bin/generate-client:9-26`, `api/tests/test_contract.py:25-46`, Q1.
20. kept — Server route components load page data, with client components for interactive behavior. `W/app/(public)/verify/page.tsx:19-32`, `W/components/bid-form/bid-form.tsx:1-16`.
21. partly — The API owns pricing and permissions. The increment table is reused for the bid controls as allowed. A separate hard-coded highest amount and client-side range message can disagree with the API. `W/lib/api/bids.ts:5-6`, `W/components/bid-form/amount.ts:1-18`, `W/components/bid-form/bid-form.tsx:81-85`.
22. kept — The verifier is shared between the browser and Node and uses Web Crypto. `W/lib/verify/fingerprints.ts:33-56`, `tools/verifier/verify.mjs:65-68`, Q2.
23. kept — Seeds and development stand-ins have separate locations and local-only guards. `A/seed/__main__.py:10-39`, `A/seed/load_test.py:173`, `A/settings.py:46-64`, `api/tests/test_local_only.py:1-30`.
24. kept — Operational tools, proof scripts, shared vectors, contract outputs and deployment instructions have the specified locations. `bin/setup:1-36`, `bin/generate-client:9-26`, `api/tests/log/test_sample.py:11`, `docs/deploy.md:100-107`.

### 3. Conventions

25. kept — Python resource modules and request and response models use the specified naming conventions. Table names follow the model, including the explicitly named `listing_category_before`. `A/schemas/bids.py:1-30`, `A/routers/bids.py:16-24`, `M:174-181,259-270`.
26. kept — Monetary and timestamp columns use `_cents` and `_at`. `M:156-159,238-245,276-280,340-347`.
27. kept — Shared components and library modules use kebab-case and adjacent CSS modules. `W/components/bid-form/bid-form.tsx:7-17`, `bin/rules.py:221-238`, `api/tests/test_rules.py:113-116`, Q1.
28. kept — Money, times and countdown formats are centralized. `W/lib/format.ts:1-53`, `W/components/countdown/countdown.tsx:28-37`.
29. kept — Local Geist fonts and shared light and dark design variables are present. `W/app/layout.tsx:10-24`, `W/styles/tokens.css:3-52,72-99`.
30. partly — Runtime settings use their intended modules. The generator and test code have exceptions absent from N14. `W/lib/env.ts:1-44`, `W/openapi-ts.config.ts:4-7`, `bin/rules.py:74-83`.
31. not checked — The universal claim about accessible icon names, visible focus and every status having a non-color indication needs complete rendered coverage. Examples exist at `W/components/watch-heart/watch-heart.tsx:33-38` and `W/components/notice-bell/notice-bell.tsx:94-105`.
32. kept — Per-request rendering, no Server Actions and no shared page cache. `W/app/layout.tsx:31-35`, `api/tests/test_rules.py:109-112,189-202`, Q1.
33. kept — The front end uses the provided image copies, with no Next.js image optimizer. `W/components/featured-banner/featured-banner.tsx:19-31`, `W/components/admin-listings/admin-listings.tsx:60-65`, `api/tests/test_rules.py:157`.
34. kept — One checked category list serves browsing and selling. `W/lib/categories.ts:4-34`, `A/schemas/listings.py:8-32`.
35. kept — Expensive password and image work is moved off the event loop. External publication, mail and database dumps use worker paths. `A/accounts/passwords.py:21-31`, `A/listings/photos.py:211-238`, `A/tasks.py:121-172`.
36. not checked — F29 and N22 require stopping only servers started by the caller, by PID. No processes were started in this review. The complete history of earlier process cleanup could not be established from `web/playwright.config.ts:11-37` and Q1.

### 4. Data

37. kept — Users have unique case-insensitive email and display name keys, deletion fields and the notice cursor. `M:37-69`, `A/accounts/deletion.py:90-96`.
38. kept — Sessions store token hashes, last 30 days and end server-side. `M:72-81`, `A/accounts/sessions.py:13-20,40-62`.
39. kept — Confirmation and reset tokens are single-use, expire from the request and initially have no stored plaintext token. `M:113-130`, `A/accounts/email_confirmation.py:16-25,60-82`, `A/accounts/password_reset.py:15-19,66-104`.
40. kept — Invites last seven days, have a unique admin action and lose their invited email after use or expiry. `M:429-451`, `A/accounts/invites.py:14-17,40-59`.
41. kept — Listings have unique lot numbers, categories and a generated full-text search column with a GIN index. `M:133-169`, `A/schemas/listings.py:8-32`.
42. kept — The category migration records previous categories. `M:174-181`, `api/alembic/versions/0004_seven_categories.py:14-43`.
43. kept — Listing photos have unique positions and checking metadata. The listing rules require the permitted photo count. `M:190-217`, `A/listings/rules.py:37-65`.
44. kept — One auction belongs to each published listing and carries its status, timing, price, leader and bid count. `M:220-245`.
45. kept — Auction bidder numbers are per auction, the seller has number zero and deleted accounts lose their link. `M:248-256`, `A/auctions/opening.py:15-16`, `A/accounts/deletion.py:174-180`.
46. kept — Bid sequence and client-token uniqueness are enforced per auction and bidder. `M:259-280`.
47. kept — Bid salts are encrypted until reveal. `M:283-290`, `A/log/seals.py:15-30`.
48. kept — Log entries are uniquely sequenced and append-only, including the database trigger. `M:293-309`, `api/alembic/versions/0002_features.py:530-540`, `api/tests/db/test_append_only.py:38`, Q1.
49. kept — Watches are unique per user and auction. `M:312-319`, `A/listings/watches.py:27-37`.
50. kept — Notification deduplication, sent, skipped, claimed and stuck information and the descending notice index exist. `M:454-485`.
51. kept — Orders are unique per auction and store the price split, provider reference, payment status and deadline. `M:322-347`.
52. kept — Payment event IDs are unique. `M:350-359`, `A/payments/events.py:24-53`.
53. kept — At most one provider-account row records the chosen account, mode and stop time. `M:362-372`. The initial mode issue is assessed under P79.
54. kept — Ratings are unique per order and writer, with a one-to-five constraint and removal metadata. `M:375-393`.
55. kept — The admin log uses account and resource IDs and an append-only trigger. `M:396-426`, `api/alembic/versions/0002_features.py:530-540`, Q1.
56. kept — One published fingerprint and commit reference per auction. `M:488-496`, `A/log/publishing.py:131-139`.
57. kept — Shared limits are stored by key and updated atomically. `M:499-506`, `A/accounts/rate_limits.py:23-45`.
58. kept — Live tickets use a hash, current session, one-minute lifetime and single-use update. `M:509-521`, `A/live/tickets.py:32-67`.
59. kept — Heartbeat rows support ten-second writes and stale reporting. `M:84-91`, `A/ops/health.py:13-14,28-36`.
60. kept — Operation records cover backups, restore tests and overdue reporting. `M:94-110`, `A/ops/due.py:13-37`.
61. kept — The base model maps integers to bigint and timestamps to timezone-aware columns. Auction time comes from PostgreSQL. `M:29-34`, `A/auctions/clock.py:17-24`.
62. kept — Async sessions are scoped to requests and tasks. Explicit queries load related data. `A/db/engine.py:12-24`, `A/dependencies.py:26-36`, `A/tasks.py:121-151`.
63. kept — Application revisions have an `app` branch distinct from Procrastinate. `api/alembic/versions/0001_accounts_and_operations.py:8-12`, `api/alembic.ini:1-18`.
64. kept — The migration round trip runs on a fresh database. `checks/test:13-21`, `api/tests/db/test_round_trip.py:64`, Q1.
65. kept — The category downgrade restores original names where appropriate and maps subsequent choices back. `api/alembic/versions/0004_seven_categories.py:44-66`, `api/tests/test_migrations.py:83-145`, Q1.
66. kept — The notice migration has an upgrade and downgrade for the cursor and index. `api/alembic/versions/0008_notices_seen.py:13-28`, `api/tests/test_migrations.py:151`, Q1.
67. kept — The worker queue migration exception is documented with independent release, backup and pre/post steps. `docs/deploy.md:240-252`, `api/alembic/procrastinate-head.txt:1`, `api/pyproject.toml:15`.
68. kept — Migration commands name their branch or use `heads`. `bin/setup:30`, `checks/test:17-20`, `docs/deploy.md:233-236`.
69. not checked — No historical editing of a merged revision, removal only after old code stops using it, and the future removal of old category support and the copy table require release-by-release evidence. `docs/spec.md:385-387,418`, `api/alembic/versions/0004_seven_categories.py:14-66`.

### 5. The hard parts

70. kept — Account serialization, auction row locking, database time, duplicate receipt lookup and the rolling bid limit occur in the bid transaction. `A/auctions/bidding.py:57-111,180-209`.
71. kept — The price calculation uses each bidder's highest maximum, the earlier winner on a tie, the second highest's increment and the winner's cap. `A/auctions/price.py:25-63`, `A/auctions/increments.py:7-22`, `W/lib/verify/price.ts:1-45`.
72. kept — A qualifying late bid adds an extension to two minutes after acceptance in the same transaction. `A/auctions/extension.py:12-34`, `A/auctions/bidding.py:153-157`.
73. kept — The worker's quarter-second loop uses database due times, row locking and separate transactions. It catches overdue work after restart. `A/worker.py:23-58`, `A/auctions/opening.py:19-68`, `A/auctions/closing.py:30-46,108-135`, Q6.
74. kept — Ticket-first WebSocket authentication, Origin checking, 100 requested lots and the 100 own live lots ending soonest are implemented. `A/live/viewers.py:33-62`, `A/schemas/live.py:13-16`, `A/live/state.py:16,85-95`.
75. partly — Updates are coalesced at 200 ms and include price, count, status, end and private standing. The increment and short-lived leadership transition are missing. `A/live/hub.py:19,156`, `A/live/state.py:30-35,126-133`, `W/lib/live.ts:65-85,105-112`, `W/components/live-provider/live-provider.tsx:149-158`.
76. kept — The live client reconnects with backoff, sends a fresh ticket and current subscriptions, and bidding waits while disconnected. `W/lib/live.ts:129-160,183-207,242-244`, `W/components/bid-form/bid-form.tsx:78-80,91-93,225-233`.
77. kept — Email claims, successful completion, known refusal retries and old uncertain-claim alerts implement once-only delivery. `A/notify/sending.py:19-67`, `A/notify/due.py:88-108`.
78. kept — Link tokens are made by the sending code and only their hashes are persisted. Expiry starts when requested. `A/accounts/link_tokens.py:11-20`, `A/accounts/password_reset.py:49-63`, `A/notify/sending.py:42-45`.
79. partly — A locked order reuses its open Checkout session and limits its lifetime. The first provider association can be live and Checkout creation does not select cards only. `A/payments/account.py:31-45,58-82`, `A/payments/checkout.py:15-54,62-90`.
80. kept — Settlement reads the session, checks the order and payment status and commits once. `A/payments/settle.py:133-182`, `api/tests/payments/test_payment.py:276-289`, Q6.
81. kept — The webhook uses the raw body, signature verification, unique event insertion and post-commit work. `A/routers/stripe_webhook.py:15-30`, `A/payments/events.py:24-53`, Q6.
82. kept — The 48-hour sweep closes an open payment page and checks what happened before declaring an order Unpaid. `A/payments/opening_orders.py:11,32`, `A/payments/deadline.py:12-41`.
83. kept — A five-percent fee rounds half up in whole cents, with the remainder recorded for the seller. `A/payments/fees.py:3-16`.
84. kept — After the first association, a different Stripe account or mode stops payments and moves outstanding deadlines on recovery. `A/payments/account.py:52-108`, `A/payments/due.py:19-47`. A real same-account replacement remains to be demonstrated.
85. kept — The founder's formula, lot-bearing body, canonical JSON and 19-record sample are shared between both implementations. `A/log/fingerprints.py:24-31,60-78`, `W/lib/verify/fingerprints.ts:33-56`, `api/tests/log/test_sample.py:38-55`, `W/tests/fingerprints.test.ts:61-90`, Q2.
86. kept — Salt generation, encrypted storage, reveal at close and receipt-code construction are present. `A/log/seals.py:15-30`, `A/auctions/bidding.py:122-146`, `A/auctions/closing.py:55-89`, `A/log/fingerprints.py:77-78`.
87. broken — Neither saved files nor paged logs enforce the promised repeatable-read snapshot. `A/log/public_log.py:66-134`, `A/routers/bid_logs.py:15-35`, `A/db/engine.py:12-24`.
88. partly — The saved fields and checks for lot, chain, code, start, price and altered entries exist. The page displays two Unsold checks while the standalone verifier executes and displays five. `A/log/public_log.py:51-63,115-134`, `W/lib/verify/checks.ts:102-125`, `W/components/verify-result/verify-result.tsx:181-215`, `tools/verifier/verify.mjs:66-76`, Q2.
89. kept — Publishing starts after the close's commit and checks for an existing public copy. The result exposes the final fingerprint and comparison. `A/auctions/closing.py:105-131`, `A/log/publishing.py:65-98`, `W/components/verify-result/verify-result.tsx:260-290`.
90. kept — Upload and photo-processing paths use private uploads and resized 400, 800 and 1,600 pixel WebP copies. `A/listings/photos.py:41,124-153,211-238,265-297`, `W/lib/api/listing-photos.ts:4-22`.
91. partly — Search has the generated full-text index, numeric lot lookup, filters, paging and ordinary supporting indexes. There is no corresponding index for the recently-closed sort. `M:145,151,161-169,229-232`, `A/listings/browse.py:35-43,87-108,117-142`.
92. partly — Catalog, watchlist, My bids, My listings, profile, receipt and refusal views subscribe to live data. Bid review and admin listings do not. The original lot status also controls whether bidding is available. `W/components/live-provider/live-provider.tsx:248-266`, `W/components/lot-dialog/lot-dialog.tsx:63-65,108-114`, `W/components/admin-listings/admin-listings.tsx:58-109`.
93. kept — The four lot lists support paging and retain unpaged responses. Profiles include end times. `A/listings/watches.py:48-62`, `A/auctions/my_bids.py:45-60`, `A/accounts/profiles.py:54-78,107-110`, `A/routers/my_listings.py:12-29`.
94. partly — Bell events, 20 newest notices, monotonic seen marks and live/focus/minute refresh are implemented. Failed reads look empty, and the client can clear a later notice. A late watch can miss its event entirely. `A/notify/notices.py:35-70,89-114`, `A/notify/due.py:37-85`, `W/components/notice-bell/notice-bell.tsx:39-80,106-110`.
95. partly — The lot places bid history before the form and reloads it for live changes. The first closed response includes an extra reveal entry. Retries and concurrent pagination can lose the latest page. `W/components/lot-dialog/lot-dialog.tsx:108-114`, `W/components/bid-log/bid-history.tsx:40-80`, `A/log/public_log.py:75-99`.
96. kept — Verify a bid requests sold and unsold lots in one recent-close query and opens verification on that page. `W/lib/api/lots.ts:27-39`, `W/app/(public)/verify/page.tsx:19-32`, `W/components/closed-auctions/closed-auctions.tsx:25-69`, `A/schemas/lots.py:25-55`.
97. kept — Server-based countdowns use the specified units and seconds under a day. `W/lib/format.ts:28-39`, `W/components/countdown/countdown.tsx:16-37`, `W/components/countdown/server-clock.ts:26-58`.
98. kept — The restyled banner, controls, header, categories, focus contrast and search shortcut are present in the selected components. `W/components/featured-banner/featured-banner.tsx:19-67`, its CSS at lines 8-37,160-164,206-220, `W/components/catalog-controls/catalog-controls.tsx:200-240`, `W/components/search-box/search-box.tsx:51-63`, `W/styles/tokens.css:11-13,45-53`. Exact rendered agreement is left to QA.
99. kept — Legacy category inputs are accepted and mapped, and the new response category list is used. `A/schemas/listings.py:8-32`, `A/schemas/lots.py:37-38`, `api/tests/test_migrations.py:83-145`.
100. partly — The compatibility script fetches tags, compares the newest baseline and handles stale exceptions. It misses a newly introduced enumeration where the old request accepted unrestricted values, among other unpaired schema cases. `bin/api-compat:16-44,148-188,205-229,249-270`, Q3.
101. partly — The production-like load report met its bid, update and search latency targets. Page measurements cover HTTP loads, and the published search dataset bypasses the approved auction writers. `proof/results/load/20261228T141428Z-25e5847.md:40-49,74-87,90-133`, `proof/load/_load.py:280`, Q1.

### 6. Security and privacy

102. kept — Required environment values, the seal key shape and the CSRF secret length are checked. Development service overrides are guarded. `A/settings.py:21-30,46-64,83-126`, `W/lib/env.ts:1-44`, `api/tests/test_settings.py:52-84`, Q1.
103. kept — Only the three specified browser settings are rendered and read from the root attributes. `W/app/layout.tsx:31-45`, `W/lib/public-env.ts:1-5`.
104. kept — Server-side sessions, random tokens, secure cookie attributes, Argon2 and a dummy password check are present. `A/accounts/sessions.py:13-20,40-62`, `A/routers/auth.py:20-44`, `A/accounts/passwords.py:8-31`, `A/accounts/sign_in.py:14-39`.
105. kept — Private routes and admin actions use account checks and resource filtering. Orders are restricted to their two parties and only the seller receives the fee fields. `A/dependencies.py:49-88`, `A/payments/orders.py:45-58`, `A/routers/orders.py:15-22`, Q6.
106. kept — Public resources are separated, with optional viewer information for the appropriate fields. `A/main.py:98-136`, `A/routers/profiles.py:11-26`, `api/tests/test_route_access.py:47-60`, Q1.
107. kept — State changes use Origin and signed-in session CSRF protection, with the signed Stripe webhook exception. `A/dependencies.py:91-103`, `A/routers/bids.py:42-47`, `A/payments/events.py:24-39`, `api/tests/test_shared_checks.py:141-190`.
108. partly — Twenty accepted bids in a rolling minute, invite limits and per-account confirmation and reset limits exist. The promised pre-release reset-request address limit remains unresolved. `A/auctions/bidding.py:194-209`, `A/accounts/invites.py:14-17,40-45`, `A/accounts/email_confirmation.py:16-33`, `A/accounts/password_reset.py:15-45`, `stories/BUG-77.md:8-18`.
109. kept — The front-end proxy sets a fresh nonce, CSP, HSTS, `nosniff` and referrer policy without making access decisions. `W/proxy.ts:5-27,30-52`.
110. kept — Link tokens are delivered by email and passed in request bodies to API operations. `A/accounts/link_tokens.py:11-20`, `W/app/(account)/confirm-email/page.tsx:10-27`, `A/routers/email_confirmations.py:27-39`.
111. kept — Deletion clears personal fields, bidder links, written-rating attribution, private notification records and account-linked order parties while preserving log entries and amounts. `A/accounts/deletion.py:90-96,166-185`, `api/tests/accounts/test_deletion.py:389-507`, Q1.
112. kept — Both notice endpoints are protected and use the current user's ID. Internal notification messages carry only that ID. `A/routers/notices.py:9-29`, `A/notify/queue.py:52-55`.
113. kept — Admins cannot bid. Removal reasons stay out of the public log and removal emails. Public rating writers are hidden, with admin-only access to them and unpaid counts. `A/routers/bids.py:42-47`, `A/auctions/cancelling.py:42-46`, `A/notify/messages/listing_removed.py:1-24`, `A/accounts/profiles.py:18-25,44-50`, `A/admin/ratings.py:38-45`.
114. partly — The schemas enforce the main input limits. The password message still lacks its upper bound. Location is required as nonblank text of up to 60 characters, without verifying that it contains a city and state. `A/schemas/fields.py:44-52`, `A/schemas/listings.py:46-53`.
115. partly — The Python event collector disables sensitive request collection and sets the user ID. Web server logging does not supply that ID or mask email-shaped text. `A/observability.py:48-69,84-97`, `W/lib/log.ts:9-28`, `W/instrumentation.ts:14-21`.
116. not checked — The current release's actual dependency and secret-scan findings and production absence of secrets were not independently established. The relevant jobs exist at `.github/workflows/pod.yml:17-29,46-52`. Q1 shows successful project checks, with the approved Pillow exception.

### 7. Errors and logging

117. kept — Area refusal handlers and validation errors return stable error structures. Unexpected failures receive the common message. `A/main.py:139-200`.
118. kept — Every handled non-401 bid refusal gets the support setting. The front end offers a text address and encoded report link, leaving the maximum out of the report template. `A/main.py:147-166`, `W/lib/api/bids.ts:21-34`, `W/components/report-refusal/report-refusal.tsx:15-29`.
119. partly — A receipt follows acceptance, and unacknowledged bids retain their retry token. The client creates the token on confirmation instead of when the review opens. `W/components/bid-form/bid-form.tsx:73-75,88-119`, `A/routers/bids.py:49-59`.
120. partly — Shared API failures time out at ten seconds, and field errors generally preserve entered values. The range message can be false, the bell suppresses a failed read, and the direct photo upload uses a two-minute timeout. `W/lib/api/client.ts:22-32`, `W/components/bid-form/bid-form.tsx:81-85`, `W/components/notice-bell/notice-bell.tsx:39-44`, `W/lib/api/listing-photos.ts:11-22`.
121. partly — The worker has its permitted broad handlers. Some named exceptions elsewhere turn directly into ordinary values, contrary to the strict re-raise, response or report rule. `A/worker.py:31-57`, `A/accounts/email_confirmation.py:53-57`, `A/log/checks.py:34-45,77-88`. See BUG-86.
122. kept — Bid acceptance, payment and sent-email completion follow database commits. `A/routers/bids.py:52-59`, `A/payments/settle.py:169-182`, `A/notify/sending.py:43-67`.
123. partly — Sentry is configured for the API, worker, browser and web server with restricted request collection. The web error path lacks the promised signed-in identity. `A/observability.py:31-69`, `A/worker.py:61-65`, `W/lib/sentry-options.ts:1-8`, `W/instrumentation-client.ts:1-20`, `W/instrumentation.ts:5-21`.
124. partly — JSON logging and request IDs are implemented. No email-shaped-text substitution appears in `logLine`, and the web server does not add a user ID. `W/lib/log.ts:5-28`, `W/instrumentation.ts:14-21`, `A/observability.py:84-97`.
125. not checked — Alert delivery to actual team members within five minutes requires configured Sentry projects and a host. `docs/deploy.md:66-68,195-200`.

### 8. Tests and checks

For P126–P150 the source line is the corresponding line of `rules/fastapi.md`, starting at line 63. P151–P169 similarly follow `rules/nextjs.md` from line 52. Where Q1 and a negative test are cited together, the passing regression supplies evidence that the fixture was rejected. A successful run on good code alone does not establish that a tool rejects bad code.

126. not checked — Ruff lint and formatting are invoked with the specified extra rules. No separate bad-input tool rejection was established. `checks/lint:11-17`, `api/pyproject.toml:36-45`, Q1.
127. not checked — Strict mypy runs against application and local code. No bad-type run was located. `checks/types:12`, Q1.
128. not checked — pip-audit is invoked with the founder-approved one-advisory exception. Current rejection of another known advisory was not demonstrated. `checks/lint:15-17`, `api/tests/test_scripts.py:126`, PRD lines 218-232.
129. kept — Fresh-database application downgrade and combined upgrade. `checks/test:13-21`, `api/tests/db/test_round_trip.py:64`, Q1.
130. kept — The API schema contract refuses stale generated outputs. `bin/generate-client:9-26`, `api/tests/test_contract.py:25-46`, Q1.
131. partly — Compatibility baseline, fetching, missing schema and named changes have tests, but the comparison has gaps described in P100. `bin/api-compat:148-188`, `api/tests/test_scripts.py:354-625`, Q3.
132. kept — The rules script enumerates tracked and unignored untracked files. `bin/rules.py:110-123`, `api/tests/test_rules.py:162-202`, Q1.
133. partly — F3 catches ordinary forbidden imports. The checker builds dotted relative names without resolving them to the containing package. `bin/rules.py:144-170`, `api/tests/test_rules.py:15-18`, Q1.
134. kept — F5 detects forbidden bidding imports and bid/log constructors. `bin/rules.py:22,95-98`, `api/tests/test_rules.py:19-30`, Q1. Direct SQL auction insertion remains outside this narrower check.
135. kept — F6 detects application imports from the database package. `bin/rules.py:170-175`, `api/tests/test_rules.py:31`, Q1.
136. kept — F7 detects task and periodic declarations outside the task module. `bin/rules.py:23`, `api/tests/test_rules.py:32-37`, Q1.
137. kept — F9 checks the prescribed service imports and identifiers. `bin/rules.py:25-35,95-98`, `api/tests/test_rules.py:38-47`, Q1.
138. kept — F12 checks floating or numeric money declarations. `bin/rules.py:31-36`, `api/tests/test_rules.py:48-58`, Q1.
139. kept — F13 checks prohibited auction clock calls. `bin/rules.py:36`, `api/tests/test_rules.py:59-60`, Q1.
140. kept — F15 checks missing or empty downgrades. `bin/rules.py:177-187`, `api/tests/test_rules.py:61-66`, Q1.
141. kept — F16 checks the listed immutable-table changes. `bin/rules.py:38-46`, `api/tests/test_rules.py:67-82`, Q1.
142. kept — F17 checks the expected queue migration head. `bin/rules.py:188-201`, `api/tests/test_rules.py:83-87`, Q1.
143. kept — F18 checks bare Alembic targets. `bin/rules.py:46-50`, `api/tests/test_rules.py:88-90`, Q1.
144. kept — F21 checks application-level environment access. `bin/rules.py:50`, `api/tests/test_rules.py:91-92`, Q1.
145. broken — F22 promises detection of `insert(Notification)` and notification constructors outside the approved package. The actual inspection list omits both. `bin/rules.py:20-52,159-175,256-275`, `api/tests/test_rules.py:14-99`.
146. kept — F23 checks the location of Python Sentry initialization. `bin/rules.py:51`, `api/tests/test_rules.py:93`, Q1.
147. kept — F26 checks the prescribed blanket-handler suppression. `bin/rules.py:52`, `api/tests/test_rules.py:94-98`, Q1.
148. kept — Both immutable-table database triggers are tested by attempting forbidden changes. `api/tests/db/test_append_only.py:22-44`, Q1.
149. kept — A route-walking test detects an unprotected nonpublic route, including a negative fixture. `api/tests/test_route_access.py:47-60`, Q1.
150. kept — The API's error-collection test checks protected request values. `api/tests/test_observability.py:25-74`, Q1.
151. not checked — ESLint is configured and passed. Its independent rejection behavior was not demonstrated in the available run. `web/package.json:13`, `web/eslint.config.mjs:1-25`, Q1.
152. not checked — Strict TypeScript is invoked and passed, but no intentional type failure was established. `web/package.json:14`, `web/tsconfig.json:1-24`, Q1.
153. not checked — npm audit runs at high severity. A known-high rejection was not demonstrated. `checks/lint:19-20`, Q1.
154. kept — Hey API client drift causes the contract check to fail. `bin/generate-client:21-26`, `api/tests/test_contract.py:40-46`, Q1.
155. not checked — `next build` runs and the environment module imports `server-only`. No report demonstrated a failing browser import. `web/package.json:16`, `W/lib/env.ts:1`, Q1.
156. kept — The web rules use the same repository file inventory. `bin/rules.py:110-123,202-246`, Q1.
157. partly — N1 rejects ordinary helpers in the route tree but explicitly accepts CSS modules. `bin/rules.py:101-104,202-206`, `api/tests/test_rules.py:99`, Q5.
158. kept — N3 rejects direct `fetch` outside the wrapper folder in the checked application code. `bin/rules.py:53`, `api/tests/test_rules.py:100-101`, Q1.
159. partly — N5 checks application WebSocket construction but exempts test folders beyond the written rule. `bin/rules.py:54`, `api/tests/test_rules.py:102-106`, Q1.
160. kept — N7 restricts verifier imports. `bin/rules.py:208-220`, `api/tests/test_rules.py:107-108`, Q1.
161. kept — N8 and N9 check prohibited server and cache directives. `bin/rules.py:55-64`, `api/tests/test_rules.py:109-112`, Q1.
162. kept — N11 checks route and library names and CSS module naming. `bin/rules.py:221-238`, `api/tests/test_rules.py:113-116`, Q1.
163. kept — N12 checks the specified formatting calls. `bin/rules.py:55-64`, `api/tests/test_rules.py:117-124`, Q1.
164. kept — N13 checks raw colors and typography, radius and shadow values. `bin/rules.py:65-73`, `api/tests/test_rules.py:125-147`, Q1.
165. partly — N14 checks ordinary application violations but allows extra generator and test exceptions. `bin/rules.py:74-83,239-246`, `api/tests/test_rules.py:148-156`, Q1.
166. kept — N15 rejects the Next.js image component import. `bin/rules.py:85`, `api/tests/test_rules.py:157`, Q1.
167. kept — N17 checks Sentry initialization locations. `bin/rules.py:86-90`, `api/tests/test_rules.py:158`, Q1.
168. kept — Web-server and browser Sentry tests exercise protected request values. `web/e2e/errors.spec.ts:5-48`, Q1.
169. kept — Playwright runs through the standard regression script. `checks/test:34-36`, `web/playwright.config.ts:4-37`, Q1.
170. kept — All three project check scripts load their check-only environment and set up dependencies. `checks/test:5-9`, `checks/lint:5-9`, `checks/types:6-10`, Q1.
171. kept — The full regression reads the chosen GitHub setting, runs the suite and has a test for the alternate skip behavior. `checks/test:23-36`, `api/tests/test_scripts.py:108-121`, Q1.
172. not checked — The promised exhaustive coverage of every endpoint and permission was not independently mapped to every test. The suite includes route coverage, HTTPX integration and permission tests. `api/tests/test_route_access.py:47-60`, `api/tests/test_shared_checks.py:141-190`, Q1, Q6.
173. partly — The in-memory queue is available and some jobs run twice. The payment-settlement test calls the underlying function twice and does not exercise that task through the queue twice. `api/tests/support/tasks.py:10-29`, `api/tests/payments/test_payment.py:276-284`, `api/tests/payments/test_deadline.py:304-319`.
174. partly — Price, increments, seals, fingerprints and the founder's sample have shared coverage. The sealed-log directory is consumed by Node without the equivalent pytest check. `api/tests/log/test_checks.py:26-32`, `web/tests/verify.test.ts:33`, `api/tests/log/test_sample.py:41-55`, Q2.
175. kept — Public log JSON and concurrency have integration coverage. `api/tests/log/test_saved_log.py:29-92`, `api/tests/log/test_public_log.py:160-180`, Q1, Q6.
176. kept — Node tests and Playwright execute against the configured applications. `web/package.json:15-16`, `web/playwright.config.ts:11-37`, Q1.
177. kept — Compatibility fixtures cover named breaks, additions, exceptions, stale tags, failed fetches and missing baselines. `api/tests/test_scripts.py:354-625`, Q3. The implementation gap in P100 remains.
178. kept — Release-pattern scratch comparisons and backup storage failure tests exist and ran. `api/tests/test_scripts.py:693-710`, Q4. The kit owns the actual merge-stop behavior.
179. kept — Cross-account and deletion-link tests exist, including private and public distinctions. `api/tests/accounts/test_deletion.py:389-507,650-677`, Q6.
180. kept — Published proof scripts and results include failures as well as successful reruns. `proof/results/auctions/20261225T111847Z-f6d08bf.md:6`, `proof/results/auctions/20261225T112934Z-78b0d43.md:6`, Q6.
181. partly — The load proof exercises the requested interval and workload. Incorrect refusal codes are not all rejected, and the operations proof overlooks 4xx responses. `proof/load/close.py:90-125`, `proof/operations/_ops.py:228-231`, Q1.
182. kept — The restore proof covers the maximum backup age, fresh environment and all five auction statuses, including negative runs. `proof/operations/test_run.py:104-109`, Q1 lines 27-30.
183. kept — Production startup is tested with absent and empty settings and invalid sensitive values. `api/tests/test_settings.py:52-84`, `web/tests/env.test.ts:13-23`, Q1.
184. not checked — Compliance with every historical rule about simultaneous vector changes, isolated migrations, protected branches and reviewer approval of compatibility exceptions was not established from the final tree. `rules/nextjs.md:39`, `rules/fastapi.md:27-30,57`.

### 9. Running it

185. kept — Setup installs the required tools, dependencies and browser, supports tools-only mode, starts PostgreSQL and migrates. Repeated setup was recorded. `bin/setup:12-36`, `bin/tools.sh:5-24`, Q1.
186. partly — The deployment instructions cover services, CORS, Stripe, monitoring, environment separation and migration. They leave out the agreed address limit and the card-only prerequisite from the Stripe setup step. `docs/deploy.md:19-68,100-107`, `README.md:83`.
187. kept — The initial admin is confirmed, named, passwordless and safe to seed again. `A/accounts/first_admin.py:12-29`, `A/seed/__main__.py:10-39`, `api/tests/test_seed.py:1-45`.
188. kept — Both applications have health and version routes. Database health and stale worker reporting are implemented. `A/routers/health.py:17-36`, `A/ops/health.py:13-36,53-69`, `W/app/healthz/route.ts:1-10`, `W/app/version/route.ts:1-12`.
189. kept — The private nightly dump, latest-30 retention, scheduled catch-up and overdue alert are implemented. `A/ops/backup.py:32-35,46-92,119-142`, `A/ops/due.py:13-35`, Q4.
190. kept — The periodic restore task uses a temporary database, checks closed results and drops the database. The separate launch proof covers every status. `A/ops/restore_test.py:32,74-102,119-149,170-195`, `docs/deploy.md:189-198`, Q1.
191. kept — The release pattern covers every changed file and backup failure stops the merge. `release.config:1-5`, `release:157-170`, Q4. The previously acknowledged checkout-order risk in BUG-277 remains.
192. partly — `bin/live-check` tests all three health URLs and invokes verification. It fails to require exactly 200. `bin/live-check:8-18`, `api/tests/test_scripts.py:59-85`.
193. kept — The deployed-commit command compares front-end and API versions. `bin/deployed-commit:19-25`, `api/tests/test_scripts.py:34-48`, Q1.
194. not checked — The inventory script exists. A development inventory and the founder's separate review-copy disposition are recorded, but no complete environment inventory was independently established. `bin/log-inventory:1-31`, `.pod/reports/STR-35-build-20261224T140414Z.md:26`, PRD lines 333-335.
195. kept — The separate verifier runs against closed auctions across pages, checks the file's identity and fails failures. `bin/verify-all:29-76`, `api/tests/log/test_log_scripts.py:88-185`, Q1.
196. kept — Instructions give first deployment, successive migrations, healthy-copy switching and restart procedures. The application has a deployment ID. `docs/deploy.md:70-97,117-141`, `web/next.config.ts:3-9`, Q1 lines 27-32.
197. kept — Rollback uses the previous builds on the newer schema. The recorded proof restored service and retained accepted bids. `docs/deploy.md:145-153`, Q1 line 31.
198. kept — The launch checklist includes the founder's four requirements and records two further outstanding live-environment checks. `docs/deploy.md:100-107`.
199. kept — Weekly update checks cover both uv and npm. `.github/dependabot.yml:1-10`.
200. kept — Sample-data and load-test paths exist separately from first-admin creation. `bin/sample-data:1-15`, `A/seed/__main__.py:10-39`, `A/seed/load_test.py:21`. The load seed's unauthorized write path is counted at P13.

### 10. Tools

201. kept — Next.js 16.5.3 or later within the selected major, TypeScript, App Router and Node 26. `web/package.json:6-21,32-33`, `bin/tools.sh:5-11`.
202. kept — FastAPI 0.168, Python 3.14, SQLAlchemy 2, Alembic and Pydantic settings. `api/pyproject.toml:5-20`.
203. kept — PostgreSQL 19 for development and tests, with psycopg 3 for async access. `compose.yaml:7`, `api/pyproject.toml:16`, `A/db/engine.py:12-19`.
204. kept — Procrastinate 3.12.0 in PostgreSQL. `api/pyproject.toml:15`, `A/tasks.py:31-37`.
205. kept — ESLint, strict TypeScript, Playwright, Node test runner, Hey API and Sentry's Next SDK. `web/package.json:13-33`.
206. kept — uv, Ruff, mypy, pytest, HTTPX, pwdlib Argon2, Pillow, HEIF and Sentry's Python SDK. `api/pyproject.toml:6-37`, `bin/tools.sh:5-18`.
207. kept — pip-audit, npm audit, Dependabot and k6. `checks/lint:15-21`, `.github/dependabot.yml:1-10`, `load/close.js:1-12`, Q1.

## Founder decisions

The founder approved the named phase 2 recommendations explicitly. General document approvals have not been treated as individual approval of every implementation assumption. Later choices replace earlier ones.

### Original product and subsequent rulings

| Decision | Verdict | Evidence |
| --- | --- | --- |
| “Build the app they describe.” Lotline, invite-only auctions for US users. | kept | `web/app/layout.tsx:26-29`, `A/routers/sign_up.py:1-35`, `W/lib/format.ts:3-24`. |
| “No host: ignore Render … I will handle deployment.” | kept | `release.config:1`, `docs/deploy.md:1-17`. |
| “Tier: Medium, the recommended one.” Next.js, FastAPI and PostgreSQL. | kept | P1–P4, P201–P204. |
| Use the founder's technical stack and retained outside services. | kept | P4, P201–P207. |
| Founder-only settings supplied “later”. | kept | `A/settings.py:83-126`, `W/lib/env.ts:1-44`. Actual values are external. |
| Use one fixed increment table, including $10 from $500 and $25 from $1,000. | partly | `A/auctions/increments.py:7-22` is correct. The live dialog can continue showing the previous increment. |
| Maximums become public under pseudonyms after close. A leader cannot lower their maximum. Extensions last two minutes. | kept | `A/auctions/price.py:41-50`, `A/auctions/extension.py:12-34`, `A/auctions/closing.py:55-89`. |
| Publish final fingerprints in a public code repository. | kept | `A/log/publishing.py:65-98,142-202`. External publication has not been checked on production. |
| Stripe test mode only, a 48-hour payment window and a 5% seller fee. | partly | `A/payments/opening_orders.py:11,32`, `A/payments/fees.py:4-16`, `A/payments/account.py:31-82`. Initial live credentials are not refused. |
| Procrastinate schema changes are reversed by restoring a backup. | kept | `docs/deploy.md:240-252`. |
| Full tests on “GitHub.” | kept | Trusted spec line 9, `checks/test:34-36`, `api/tests/test_scripts.py:108-121`, Q1. |
| Keep the five-per-hour confirmation and reset-link limits. | kept | `A/accounts/email_confirmation.py:16-33`, `A/accounts/password_reset.py:15-45`. |
| Accept exact-address access to resized draft images. | kept | `A/listings/photos.py:253-275`, `A/storage.py:1-40`, Q6. This is an approved privacy exception. |
| Accept reset-request work temporarily, with the address limit and host timing check due before release. | partly | `A/routers/password_resets.py:21-30,38-59`, `docs/deploy.md:106`, BUG-77. |
| Accept lost-answer confusion temporarily and fix account creation and password reset together. | partly | `W/components/join-form/join-form.tsx:26-35`, `W/components/password-reset/new-password-form.tsx:36-50`, BUG-36. No final resolution was established. |
| Add the two link-check endpoints to the public rule. | kept | Trusted F19, `A/routers/password_resets.py:64-67`, `A/routers/sign_up.py:10-35`. |
| Stop only the servers a worker started, by PID. | not checked | The rule appears in both trusted rules files. No execution or historical process audit was performed. |
| “20 bids in any 60 seconds.” | kept | `A/auctions/bidding.py:66-82,109,194-209`. |
| Stop bidding at $1,000,000 with two distinct messages. | kept | `A/auctions/bidding.py:223-241`, `A/auctions/errors.py:72-87`, `W/components/bid-form/bid-form.tsx:237-242`. |
| “Follow the server's clock.” | kept | `W/components/countdown/server-clock.ts:26-58`, `A/auctions/clock.py:17-24`. |
| Accept grouped placeholder cards. | kept | `W/components/catalog/catalog.tsx:79`. |
| Accept the one made-up bid-token scan exception. | kept | `.gitleaksignore:1`. Separate later exceptions are noted below. |
| No Scheduled bid count in My listings, cancellation wording and empty-catalog wording. | kept | `W/components/my-listings/my-listings.tsx:79-98`, `A/auctions/errors.py:41-45`, `W/components/catalog/catalog.tsx:56`. |
| Leave the writer's name off public rating comments. Show only received seller ratings. Only buyers rate sellers. | kept | `A/accounts/profiles.py:18-25,44-50`, `A/accounts/ratings.py:13-34`. The sample-data departure is noted below. |
| “No exception” to the five auction-writing functions for sample ratings and the search load test. | broken | `A/seed/load_test.py:98-124`, `proof/load/_load.py:280`. |
| “Keep four” entries per bid-log page. | kept | `A/log/public_log.py:20-21,79-82`. The separate reveal record on the bids-only response is noted under P95. |
| Show the unpaid count only to admins. | kept | `A/routers/profiles.py:20-25`, `A/accounts/profiles.py:100-106`. |
| Show a leader a cap of one increment, never the rival's exact maximum. | kept | `A/auctions/leader_raise.py:10-23`. The later wording decision remains broken. |
| Skip only Pillow advisory CVE-2026-137940 for now and retain the documentation wording. | kept | `checks/lint:15-17`, `api/tests/test_scripts.py:126`, BUG-139. |
| “Keep sending the ending-soon email” for a first bid or watch inside the hour. | broken | `A/listings/watches.py:27-37`, `A/notify/due.py:37-46`, `A/tasks.py:175-188`. |
| The banner's failure message must wrap at every width and must never cover controls. | not checked | The banner grows with content at `W/components/featured-banner/featured-banner.module.css:8-14,206-220`. No independent rendered verification was made. |
| Fix both ended-session live-standing windows and visitor-key watch confusion. | kept | `A/live/viewers.py:40-62,99-130`, `A/live/listener.py:51-61`, `W/components/watch-heart/watch-store.ts:96-110`. |
| No original comparison photograph committed. Keep the approved drawing samples. | kept | `A/seed/listings.py:217-248`, `A/seed/photos/`. The supplied product mockup contains local drawings. |
| Use only “Raising your maximum may move the price up by as much as $X.” | broken | `W/components/bid-review/bid-review.tsx:78-83`. |
| Removal emails give no reason. | kept | `A/notify/messages/listing_removed.py:1-24`. |
| A bid after session expiry goes to sign-in without a support report. | kept | `A/main.py:148-155`, `W/components/bid-form/bid-form.tsx:122-127`. |
| The bell marks older notices beyond the newest 20 as seen. Admins see the bell. | kept | `A/notify/notices.py:16-17,89-114`, `W/components/admin-header/admin-header.tsx:1-45`. |
| Bid history precedes the form on every width. | kept | `W/components/lot-dialog/lot-dialog.tsx:108-114`. |
| Unsold results have two checks. | partly | `W/components/verify-result/verify-result.tsx:181-215` displays two. `W/lib/verify/checks.ts:102-112` and `tools/verifier/verify.mjs:70-73` retain five. |
| Accept production settings for every release backup and `release.migrations=**/*`. | kept | `release.config:1-5`, `release:157-170`, Q4. |
| Network access for compatibility checks, with the exact fetch-failure explanation. | kept | `bin/api-compat:16-27`, Q3. |
| Keep the `/` shortcut without an off switch as a known WCAG departure. | kept | `W/components/search-box/search-box.tsx:51-63`. The off switch remains BUG-198. |
| Stripe option B, the close of the payment page decides. | kept | `A/payments/deadline.py:12-41`, `A/payments/settle.py:115-152`. |
| Treat `lotline_review` as development and leave it untouched. | not checked | The founder's answer is recorded at PRD lines 333-335. The external database was not inspected. |
| “We should never allow a stripe key to move.” Preserve the original account and mode, and extend the 48-hour deadline by the actual stop. | kept | `A/payments/account.py:52-108`, `A/payments/due.py:19-47`. Actual same-account key replacement remains an outstanding live check. |
| Revisit the visual rulings, make the order photograph full width on phones and use a light keyboard outline on the banner. | partly | `W/components/order/order.module.css:10-21`, `W/components/featured-banner/featured-banner.module.css:160-164` implement the two named corrections. Full rendered parity remains for QA. |
| Leave BUG-277 low priority for now. | kept | Trusted `stories/BUG-277.md`, founder's words at PRD lines 359-361. This is a temporary disposition, not evidence that the release path was repaired. |
| Remove the web security scan from the proof suite and make it part of the founder's final review. | kept | Trusted PRD line 678. The prior proof inventory excludes that scan. Its actual execution was outside this read-only assignment. |

### Explicit phase 2 recommendations

| Decision | Verdict | Evidence |
| --- | --- | --- |
| D-1, option B, hash the previous fingerprint followed by the lot-bearing body. Use the sample as a vector. | kept | P85, Q2. |
| D-2, code, start, current price, cents, status word and one entries list without step. | kept | `A/log/public_log.py:33-37,51-63,115-134,179-190`. Snapshot consistency is separately P87. |
| D-5, all nine auction-event kinds, independent of email choices, 20 newest, seen behavior and arrival deadlines. | partly | P94. The late-watch and notification-read problems remain. |
| D-7, offer sold and unsold auctions through Verify a bid, excluding cancelled lots. | kept | P96. |
| D-8, countdown seconds under a day. | kept | P97. |
| D-9, featured label, figures, divider, dots, controls and reduced minimum height. | kept | `W/components/featured-banner/featured-banner.tsx:19-80`, its CSS at lines 8-37,64-110,133-164. Rendered measurements were not repeated. |
| D-10, catalog controls, categories, legacy mapping and smaller heart treatment. | kept | P34, P65, P98, P99. |
| D-11, header, Auctions, search shortcut, initials and arrow. | kept | `W/components/site-header/site-header.tsx:1-80`, `W/components/search-box/search-box.tsx:51-63`, `W/styles/tokens.css:52-53`. |
| D-12, dark foreground on red primary buttons. | kept | `W/styles/tokens.css:11-13`. |
| D-13, outlined banner heart. | kept | `W/components/watch-heart/watch-heart.tsx:25-38`, `W/components/watch-heart/watch-heart.module.css:1-70`. |
| D-14, backup for every changed release. | kept | P191, Q4. |
| D-15, omit device recording from sessions. | kept | `M:72-81`. |
| D-16, retain proof results and failures for the founder to publish. | kept | P180. External publication is the founder's responsibility. |
| D-17, drawings without unlicensed photographs or an invented Fashion sample. | kept | `A/seed/listings.py:15-29,217-248`, `A/seed/photos/`. |
| D-18, signed launch checklist and one command for all closed auctions. | kept | P195, P198. The founder's signature and production run are outstanding. |
| D-19a, 60 seconds, 1,000 watchers and 50 bids per second, reporting accepted and refused separately. | kept | `proof/load/close.py:35-52,90-125`, Q1, Q6. The refusal assertion has a separate test finding. |
| D-19b, cross-account permissions with public listings readable and the approved draft-image exception. | kept | `proof/results/access/20261226T022255Z-27ad8f4.md:6-20`, Q6. |
| D-19c, newest nightly backup no older than 24 hours and verification of every log status. | kept | `proof/operations/test_run.py:104-109`, Q1 lines 27-30. |
| D-20a, 12–128 and both limits in the message. | partly | `A/schemas/fields.py:47-50`. |
| D-20b, opening a confirmation link on another device must not sign that device in. | kept | `A/accounts/email_confirmation.py:60-82`, `W/app/(public)/page.tsx:37-45`. |
| D-20c, required city and state. | partly | `A/schemas/listings.py:46-48` requires text and gives the right instruction, but accepts a location without both parts. |
| D-20d, overdue closures run on recovery. | kept | `A/worker.py:40-58`, `A/auctions/closing.py:108-135`, Q6. |
| D-20e, email times use New York time. | kept | `A/notify/messages/invite.py:12`, `A/notify/messages/outbid.py:15`. |
| D-20f, 100 own live lots ending soonest. | kept | `A/live/state.py:16,85-95`. |
| D-20g, IDs in server logs and mask email-shaped text. | broken | `W/instrumentation.ts:14-21`, `W/lib/log.ts:9-28`. |
| D-21, retained technical departures listed in the chosen spec. | kept | `A/main.py:139-200`, `A/auctions/bidding.py:109`, `A/accounts/rate_limits.py:23-45`, `A/dependencies.py:91-103`, `bin/sample-data:1-15`, `A/worker.py:31-57`, `W/lib/api/bids.ts:1-34`. |
| D-22, admin-only removal reason. | kept | `A/auctions/cancelling.py:42-46`, `A/admin/listings.py:67-98`, `A/notify/messages/listing_removed.py:1-24`. |
| D-23, support report omits the maximum and the result explains the public-copy comparison. | kept | `W/components/report-refusal/report-refusal.tsx:15-29`, `W/components/verify-result/verify-result.tsx:260-290`. |
| D-24, admins can see rating writers. | kept | `A/admin/ratings.py:38-45`, `A/accounts/profiles.py:44-50`. |

D-3, D-4 and D-6 were withdrawn. The requirements they referred to remain applicable. REQ-30 and REQ-33 were expressly excluded.

## Additions

### Inventories examined

- **Pages and navigation.** `web/app/`, including browse, profile, direct and intercepted lots, Verify a bid, invitation and account pages, settings, watchlist, My bids, orders, selling and editing pages, admin accounts, invites, listings and log. Public, account, sell and admin groupings match the approved product.
- **Routes.** The registration list in `api/app/main.py:98-136` and the corresponding modules under `api/app/routers/`. This includes listing drafts and photos, account and link operations, auction logs, receipts, live tickets, notifications, orders and admin operations, plus health, version and WebSocket paths.
- **Settings.** `api/app/settings.py:32-132`, `web/lib/env.ts:1-44`, `web/lib/public-env.ts:1-5`, `.env.example`, `release.config` and `checks/env.sh`.
- **Emails.** `api/app/notify/messages/__init__.py:12-21` loads invite, confirmation, password reset, outbid, ending soon, won, lost, sold, unsold, payment received, order unpaid and listing removed. The buyer/seller variants correspond to the trusted mockup's email sections.
- **Jobs.** `api/app/tasks.py:121-192` registers send notification, check photo, publish log, settle payment, close unpaid order, back up, test restore and sweep. The heartbeat and closer loops are in `api/app/worker.py:28-73`.
- **Tables.** All 24 named application tables in `api/app/db/models.py:37-521`, plus Procrastinate's own schema. No additional application table was found.
- **Outside services.** Stripe, Postmark, Cloudflare R2, GitHub and Sentry match the approved architecture. No additional production company was found.

### Approved additions to the original product

Keep the phase 2 bell and notice cursor, refusal report, bid history, closed-auction chooser, compatibility check, complete-release backup, category transition table and launch verifier. Their approval is recorded at PRD lines 264-271, 296-310 and in the D decisions above.

Keep the approved addressable resized draft images, the explicit link-check endpoints, the five-per-hour email limits, the no-device session choice, admin-only unpaid counts and admin-only rating writers.

Keep the extra confirmation and reset checks in the deployment checklist as operational safeguards. `docs/deploy.md:106-107` explicitly records outstanding work. They make no additional data available to customers.

### Other additions for the founder

1. **Stored sign-in attempt history. Recommendation: remove expired entries.** `api/app/accounts/sign_in.py:60-78` constructs up to five keys from an email-derived hash and records attempt times. They serve the fifteen-minute pause. Keeping expired attempts indefinitely is unnecessary for that pause. The timed-work inventory does not show cleanup for these records. BUG-27 already records this. Retain the active limit and remove stale records.
2. **Development helper actions. Recommendation: keep for local use.** `bin/sample-admin`, `bin/sample-session` and `bin/sent-mail` support development and QA alongside sample-data and tamper tooling. They are not user-facing production features. `api/app/settings.py:51-64` supplies the local guard.
3. **Additional scan exclusions. Recommendation: keep only verified false positives.** `.gitleaksignore:2-5` adds four specific proof or report matches beyond the original expressly approved test token at line 1. Their scope is individual file findings. I did not find explicit founder words approving these four additional lines in the supplied PRD or spec. They are project tooling, not a new application feature. An earlier approval of the first line does not establish approval of later lines.
4. **Sample ratings from sellers to buyers. Recommendation: remove.** `api/app/seed/ratings.py:18-19,37-42` creates the reverse ratings that the founder removed from the product. Public profile queries correctly exclude them. This affects sample data only. See BUG-248.

I found no unapproved additional production page, customer email category, commercial service or application table beyond the items described above.

## Findings

### F1. The first provider association can accept live-mode payments

Severity: critical
Category: data
Breaks: PRD REQ-8 AC1 and the founder's settled choice, “Only its test mode is used.” REQ-3 AC10 promises “Test mode: no real money moves.”
Chance: rare. The operator supplies live credentials when the application first establishes its provider account.
Proof: read. `api/app/settings.py:95-96` accepts the required secret values. `api/app/payments/account.py:31-45` recognizes live mode, and lines 58-82 save the first mode without restricting it to test. `api/app/payments/checkout.py:61-90` then creates that provider's payment session. The later wrong-mode check protects an existing association only. `docs/deploy.md:38` instructs the operator to use a sandbox, but the application does not enforce it.
Flow: broken. A participant can be offered a real payment after being promised a simulation. No ordinary user action can guarantee reversal after payment.
Live with it: no (LOSS). The potential charge is real and contradicts the agreed product.
When: release

### F2. Review bid shows an old price and countdown after another bid

Severity: critical
Category: core-flow
Breaks: REQ-3 AC10, “Before confirming, the bidder sees … current bid … the time left,” REQ-5 AC1 and spec line 367.
Chance: normal. A bidder reviews a maximum while other bidders participate in the same live auction.
Proof: read. `web/components/lot-dialog/lot-dialog.tsx:32,63-65,114` obtains the live lot but gives `first` to the bidding panel. `web/components/bid-panel/bid-panel.tsx:115-121` passes it to the form. `web/components/bid-form/bid-form.tsx:67-70,244-254` gives the review the original lot unless there has already been a moved-price refusal. `web/components/bid-review/bid-review.tsx:65-75` reads that price and original end. The separate live hook in the receipt and refusal components does not update this review.
Flow: broken. The bidder confirms against old information without a sign that it is stale. The server's final refusal prevents some invalid bids but does not correct the information shown before confirmation. No reliable one-step workaround is apparent to the bidder.
Live with it: no (MISLED). The confirmation screen can show a price or remaining time that is no longer true.
When: now

### F3. The leader's warning makes a false claim the founder expressly removed

Severity: critical
Category: core-flow
Breaks: Founder decision at PRD lines 296-300 and the approved wording at line 875, “Raising your maximum may move the price up by as much as $5.”
Chance: normal. A leader submits a raise where the current price equals their maximum and the rival's maximum plus its increment already equals that price.
Proof: read. `api/app/auctions/leader_raise.py:16-23` correctly gives the warning whenever the leader is at their maximum with a rival. `web/components/bid-review/bid-review.tsx:78-83` additionally says the old maximum “is holding the price down.” With $105 leading against $100, `api/app/auctions/price.py:31-38` gives $105 even after the leader raises. The one-step cap is correct. The claim that the price is being held down is false.
Flow: broken. The confirmation can mislead the bidder about the price consequence of a binding bid. No ordinary step reveals the rival's private maximum or corrects that claim.
Live with it: no (DECISION). The founder accepted the replacement wording specifically to avoid this false assertion. Existing BUG-189.
When: now

### F4. A last-minute watch can receive no ending-soon email or bell event

Severity: critical
Category: core-flow
Breaks: Founder decision at PRD lines 224-226, “Keep sending the ending-soon email,” REQ-7 AC2, REQ-23 AC4 and spec lines 306 and 415.
Chance: normal. A signed-in person first watches a live lot with less than a minute left, after the minute sweep.
Proof: read. `api/app/listings/watches.py:27-37` inserts and commits the watch alone. `api/app/routers/watches.py:27-31` adds no notification. `api/app/notify/due.py:37-46,61-85` creates ending-soon rows only for lots that have not ended and skips unfinished rows after the end. `api/app/tasks.py:175-188` runs that search once a minute. A watch 30 seconds before an unchanged close can therefore miss every qualifying sweep. A late accepted bid can extend the auction, so this proof relies on a watch that does not extend it.
Flow: broken. The person cannot get the promised alert after its useful time has passed. No workaround.
Live with it: no (DECISION). An ordinary watch during an auction's final minute loses the founder-approved notification. Existing BUG-192 and BUG-140.
When: now

### F5. The displayed increment can disagree with the live price

Severity: critical
Category: core-flow
Breaks: The founder's increment table, PRD lines 20-24 and 901, REQ-3 AC2 and the live message specified at `docs/spec.md:350,415`.
Chance: normal. A bid moves the current price across an increment band while another person has the lot open.
Proof: read. The original response calculates the increment at `api/app/listings/lot_view.py:121`. `api/app/live/state.py:30-35,126-133` sends no new increment. `web/lib/live.ts:105-112` replaces price, count, status and end only. `web/components/lot-dialog/lot-dialog.tsx:110-113` prints the retained increment. At $995 to $1,000, the correct step changes from $10 to $25 according to `api/app/auctions/increments.py:7-15`. The old label remains.
Flow: broken. The bidder is told the wrong size of the next price step. Reloading would fetch the updated increment, but the page supplies no sign that a reload is needed.
Live with it: no (MISLED). A user making a bid can rely on an incorrect increment. Existing BUG-190.
When: now

### F6. An auction that opens while its dialog is open still refuses to show the bidding form

Severity: high
Category: core-flow
Breaks: REQ-5 AC1, REQ-21 and N23 require the displayed lot's status to follow the live auction.
Chance: normal. A signed-in bidder opens a Scheduled lot and waits until it starts.
Proof: read. `api/app/auctions/opening.py:35-51` sets Live and notifies viewers. `web/components/lot-dialog/lot-dialog.tsx:32,45,86-114` updates the heading and countdown, but passes `first` to `BidPanel`. `web/components/bid-panel/bid-panel.tsx:69-70` still returns “Bidding opens when the auction starts.” The refresh at `web/components/closed-result/closed-result.tsx:27-32` covers a close, not this opening transition.
Flow: broken. The same dialog can say Live and prevent bidding.
Workaround: Reload the lot's address to fetch its current status and viewer. read
Live with it: no (PRD). A bidder waiting for opening cannot begin bidding in the displayed live dialog.
When: now

### F7. Admin Listings and its removal confirmation use stale bid information

Severity: critical
Category: core-flow
Breaks: REQ-5 AC1, “on every open page,” and N23.
Chance: normal. An admin searches for a live listing, then a bidder places its first bid while the admin considers removal.
Proof: read. `web/components/admin-listings/admin-listings.tsx:58-82,105-109,123-127` uses the loaded listing for price, count, status and recipient wording. It does not subscribe to the lot. The refresh at lines 97-101 occurs after removal. `api/app/admin/listings.py:67-98` obtains the affected bidders when removal actually happens.
Flow: broken. The administrator can confirm removal believing the lot has no bids and only the seller will be emailed, although bidders are affected. There is no stale indication before confirmation.
Live with it: no (MISLED). The decision to cancel a live auction is presented with incorrect consequences. Existing BUG-223.
When: now

### F8. The price-range error can exclude a valid bid

Severity: critical
Category: core-flow
Breaks: REQ-3 AC9 requires the bid field's error to use “that lot's minimum.”
Chance: normal. A leader enters an invalid amount while their existing maximum is appreciably above the current price.
Proof: read. `api/app/auctions/price.py:41-63` deliberately distinguishes the legal minimum from the suggested next bid. `api/app/listings/lot_view.py:157-162` supplies both. `web/components/bid-form/bid-form.tsx:81-85` validates against `minimum_cents` and prints `suggested_cents`. For a $500 maximum at a $300 current price the legal minimum is $500.01, while the suggestion is $510. The backend accepts the lower legal amount.
Flow: broken. The displayed range tells a bidder that valid amounts cannot be used. The interface does not disclose the true lower bound.
Live with it: no (MISLED). Someone can be led to commit a higher maximum than necessary. Existing BUG-188.
When: now

### F9. Password errors omit the approved maximum length

Severity: high
Category: prd
Breaks: D-20a and REQ-1's field table, “Use 12 to 128 characters.”
Chance: normal. A user enters a password that is too short or exceeds 128 characters during signup or reset.
Proof: read. `api/app/schemas/fields.py:47-50` enforces the upper limit but returns “Use at least 12 characters.” `web/components/join-form/join-form.tsx:75` and `web/components/password-reset/new-password-form.tsx:62-63` repeat only the minimum. A 129-character password already satisfies the displayed instruction.
Flow: works. A shorter permitted password can be submitted. The message does not explain why the longer password was refused.
Live with it: no (DECISION). The founder specifically approved stating both bounds.
When: now

### F10. Front-end server logs omit the account ID and do not mask email-shaped text

Severity: high
Category: prd
Breaks: D-20g and REQ-16 AC9, “the server and the front end's server both log the signed-in user's ID, and logged text shaped like an email address is replaced with '[email]'.”
Chance: normal. A signed-in page encounters a server rendering error and the operator reads the resulting log.
Proof: read. `web/instrumentation.ts:14-21` adds request ID, method and path only. `web/lib/log.ts:9-12` removes query text but contains no email substitution. `web/lib/log.ts:18-28` forwards ordinary printed errors through that same formatter. The browser and server Sentry collection settings do not rewrite JSON log messages. The API's own user-ID handling is separate.
Flow: works. Errors are logged, but the operator cannot identify the signed-in account from the promised field. No actual disclosure of a particular user's email was established in this examination.
Live with it: no (DECISION). The founder required both fields and masking behaviors. Existing BUG-195.
When: now

### F11. The load-test seed bypasses the founder's five allowed auction writers

Severity: high
Category: prd
Breaks: The founder's explicit answer at PRD lines 174-176, “No exception, as you recommend,” to an exception for the sample and search load writers. F5 permits only the five specified auction functions.
Chance: normal. Running the approved search and page load proof creates its dataset.
Proof: read. `api/app/seed/load_test.py:98-124` inserts live, scheduled and unsold auctions and seller numbers directly. `proof/load/_load.py:280` calls this seed. The dedicated SQL does not call `scheduling.schedule`, `opening.open` or `closing.close`. The local-only restriction at `api/app/seed/load_test.py:173` avoids a production data change but does not satisfy the founder's express decision on this exact seed.
Flow: works. The performance test runs, but its dataset bypasses the agreed auction lifecycle.
Live with it: no (DECISION). The published search and page proof uses the exception the founder rejected. Existing BUG-107.
When: now

### F12. A redirect counts as a healthy application or worker

Severity: high
Category: deploy
Breaks: REQ-16 AC9, “healthy only when it answers exactly 200,” and spec lines 384 and 454.
Chance: occasional. During a deployment a health address is redirected, or an upstream responder returns a different successful status.
Proof: read. `bin/live-check:9-15` relies on `curl -fsS` and discards the body. It never reads the status. A redirect is not a curl HTTP failure under that option. `bin/verify-all --newest` on line 18 checks the auctions endpoint separately, so an otherwise responding API can allow the entire script to succeed. The deployment guide correctly calls for an exact 200 at `docs/deploy.md:105`.
Flow: broken. An operator can receive the command's “Healthy” result for a response the deployment must reject.
Workaround: Inspect the HTTP status of each health endpoint individually, as the deployment guide requires. read
Live with it: no (PRD). The release health command can approve a misconfigured health target. Existing BUG-196.
When: release

### F13. A saved or paged bid log can combine two committed moments

Severity: medium
Category: core-flow
Breaks: REQ-20 AC5, “The file is read from one consistent moment of the data,” and the repeatable-read promise at spec line 360.
Chance: occasional. A bid or close commits between reading the auction and reading its log entries.
Proof: read. `api/app/log/public_log.py:73-98` reads the auction, log entries and optional reveal separately. Lines 105-134 do the same for the file, winner and public-copy information. `api/app/routers/bid_logs.py:15-35` adds no isolation setting and `api/app/db/engine.py:12-24` uses the database default. No repeatable-read statement or engine setting was found. A committed close can therefore supply closing entries to an answer whose auction status was read as Live.
Flow: broken. The downloaded file can disagree with its own contents and an honest auction can appear to fail verification.
Workaround: Save a fresh copy after the auction has closed. read
Live with it: no (PRD). The auction records themselves remain intact. Existing BUG-184 and BUG-97.
When: release

### F14. A short-lived lead can pass without the required outbid notice

Severity: medium
Category: core-flow
Breaks: REQ-5 AC5, “When a signed-in bidder is outbid while using the app, a notice names the lot.”
Chance: occasional. A second bid passes an accepted leading bid before the next coalesced live message.
Proof: read. `api/app/live/hub.py:19,156` folds changes into a 200 ms interval. `web/components/live-provider/live-provider.tsx:149-158` creates the notice only if its previous stored standing was leading. `web/components/bid-form/bid-form.tsx:116-119` gives the accepted receipt to the panel without recording that lead in the provider. The receipt can show a later outbid state, and a bell row can exist, but neither supplies the missed named outbid notice in this path.
Flow: broken. The live alert can be omitted during active competition.
Workaround: Open the bell to read the outbid event. read
Live with it: no (PRD). An already accepted lead can be lost without the required notice. Existing BUG-191.
When: release

### F15. A failed bell request is presented as an empty list

Severity: medium
Category: prd
Breaks: REQ-12 AC1 requires a failure message. REQ-23 AC7 reserves “No notices yet.” for a user with no notices.
Chance: occasional. The first notice read and the panel's read fail during a connection interruption.
Proof: read. `web/components/notice-bell/notice-bell.tsx:32-44` starts with an empty array and returns null on failure without recording an error. Lines 75-80 open the panel regardless, and lines 109-110 render the empty sentence. Periodic recovery is present at lines 47-55 but does not distinguish the failed request.
Flow: broken. A user with notices can be told there are none.
Workaround: Reopen the bell after connectivity returns. read
Live with it: no (MISLED). The response confuses an unavailable list with an empty one. Existing BUG-350.
When: release

### F16. Marking the bell seen can hide a later notification

Severity: medium
Category: prd
Breaks: REQ-23 AC6, “A notice that arrives after that stays new.”
Chance: occasional. A live notice is fetched while the request marking an older panel read as seen is still pending.
Proof: read. `web/components/notice-bell/notice-bell.tsx:39-45` applies each read directly. Lines 75-80 set `hasNew` to false on completion of the earlier mark without checking for a newer loaded ID. `api/app/notify/notices.py:103-114` keeps a bounded server cursor, so the record survives and can be recovered by another read.
Flow: broken. The bell can lose the new indication until another refresh.
Workaround: Reopen the panel to fetch the latest list. read
Live with it: no (PRD). The alert is temporarily wrong even though the server retains the correct notice. Existing BUG-352.
When: release

### F17. Bid-history retry and pagination can leave the wrong four bids visible

Severity: medium
Category: core-flow
Breaks: REQ-24 AC1-AC3 requires the newest four bids and four earlier ones on request, with new bids appearing at the top.
Chance: occasional. A refresh fails after an earlier page is available, or a new bid arrives during a request for older entries.
Proof: read. `web/components/bid-log/bid-history.tsx:40-52` refreshes the newest page. Lines 54-63 append a later response to whichever entries are then present. Lines 66-69 choose `showEarlier` whenever an old cursor exists, even after a failed newest-page reload. No cursor or request generation check reconciles these two paths.
Flow: broken. Retry can load older entries while the newest bid is absent. An earlier-page response can also append to an incompatible replacement page.
Workaround: Reopen the lot to load its newest history. read
Live with it: no (PRD). The visible history can omit or repeat a bid. Existing BUG-356 and BUG-358.
When: release

### F18. Checkout relies on a configuration restriction absent from the deployment instructions

Severity: medium
Category: core-flow
Breaks: Spec line 502, “Payments accept cards only,” together with REQ-8 AC6-AC7.
Chance: rare. The operator enables a delayed payment method in the Stripe sandbox and follows the deployment guide without the card-only instruction in the README.
Proof: read. `api/app/payments/checkout.py:62-79` does not select card-only payment methods. `README.md:83` mentions the prerequisite, while `docs/deploy.md:65` specifies only webhook events. `api/app/payments/settle.py:142-152` distinguishes complete but unconfirmed sessions. `api/app/payments/checkout.py:50-54` nevertheless raises OrderPaid for any complete session, and `web/components/order/pay.tsx:46-51` keeps polling a confirming answer.
Flow: broken. A buyer can receive an already-paid answer while the order is awaiting payment. No buyer action changes the provider's payment-method configuration.
Live with it: no (MISLED). The payment flow can report the wrong outcome, although the evidence does not establish a real charge. Existing BUG-217.
When: release

### F19. The compatibility check overlooks some newly restricted request values

Severity: medium
Category: test
Breaks: REQ-31 AC1 and AC3 require the build check to reject a server that stops accepting a previously accepted value.
Chance: occasional. A later endpoint change introduces an enumeration on a previously unrestricted string field.
Proof: read. `bin/api-compat:158-162` checks removed values only when both schemas already have enumerated values. Its other request checks at lines 164-174 concern limits, patterns and object properties. Introducing a finite list while retaining the same field type does not enter the old-values comparison. The passing scratch runs in Q3 cover other changes.
Flow: works. There is no established current release baseline or demonstrated incompatible deployed endpoint.
Live with it: no (PRD). The check can give a future change a passing result where the promised compatibility guard should refuse it.
When: release

### F20. Reset-request address limits and real-host timing are still outstanding

Severity: medium
Category: prd
Breaks: The founder accepted the reset-request cost “for now ... with the limit and the timing check due before the first release,” PRD lines 88-94 and BUG-77.
Chance: unknown. The actual host and proxy have not been selected. The application path takes the same queue and database work for reset requests by design.
Proof: read. `api/app/routers/password_resets.py:21-30,38-59` sets the half-second response and queue cutoff. `api/app/accounts/password_reset.py:42-47` counts the entered account or email-derived key. This is distinct from the address limit BUG-77 requires at the host. `docs/deploy.md:100-107` includes the host timing trial, but the address limit and actual timing result were not found.
Flow: works. The existing environment supports reset links. The promised production safeguard has not been demonstrated.
Live with it: no (DECISION). The founder explicitly set a pre-release deadline for both parts.
When: release

### F21. The load and operations proofs can pass despite incorrect bid refusals

Severity: medium
Category: test
Breaks: The published close and deployment proofs are meant to establish correct bidding through the load and rollout, REQ-16 AC5 and AC8, REQ-17 AC7 and AC10.
Chance: normal. The proofs are used as the launch evidence for these flows.
Proof: read. `api/app/auctions/errors.py:60-61` names the refusal `too_many_bids`. `load/close.js:85` records the returned code. `proof/load/close.py:113-119` checks a different key, `too_fast`. `proof/operations/_ops.py:228-231` counts missing answers and 5xx responses as failures while treating 4xx responses as outside that count. `proof/operations/deploy.py:92-93` relies on it. Q1 lines 23-32 records successful measured runs and its defect section explicitly identifies the gap.
Flow: works. The reported run does not show an incorrect refusal. The tests could miss one on a later run.
Live with it: yes (test gap). A weak launch proof could hide a high-impact bidding failure. Existing BUG-375 and BUG-380.
When: later

### F22. Unsold verification gives different check lists in the browser and standalone tool

Severity: high
Category: prd
Breaks: The founder explicitly accepted “the Unsold checks” at PRD lines 296-300. REQ-10 AC9 specifies two checks, and AC5 requires the separate verifier to give the same results as the page.
Chance: normal. A person downloads an Unsold auction and runs the separate verifier.
Proof: read. `web/components/verify-result/verify-result.tsx:181-185,215` selects the two relevant checks for an ordinary valid Unsold log. `web/lib/verify/checks.ts:102-112` still runs all five for an unsealed result. `tools/verifier/verify.mjs:70-73` prints every check that ran. The UI correction in STR-72 addressed only the browser half of BUG-252.
Flow: works. Both paths can verify the valid file, but the standalone report presents three extra checks for which there are no bids.
Live with it: no (DECISION). The founder settled the two-check treatment explicitly. Existing BUG-252.
When: now

### F23. A stalled direct photo upload has a two-minute failure timeout

Severity: medium
Category: prd
Breaks: REQ-12 AC1 requires the shared failure message when the server does not answer within ten seconds.
Chance: occasional. A seller selects a valid photo, receives its upload address and the storage connection stalls without returning a response.
Proof: read. `web/lib/api/listing-photos.ts:11-22` sets a 120,000 ms timeout, while `web/lib/api/client.ts:22-32` sets ten seconds for ordinary API calls. `web/components/photo-picker/photo-picker.tsx:80-100` awaits the direct upload before continuing. The longer timeout is intentional for a large slow upload, but the trusted requirements contain no corresponding failure-time exception.
Flow: broken. A seller can wait well beyond the stated failure deadline with no answer from storage.
Workaround: Retry the photo after the upload call eventually returns its failure. read
Live with it: no (PRD). The failure feedback is delayed beyond the promised time.
When: release

## Notes

- The governing rule for a live, scheduled or cancelled file differs between `api/app/log/checks.py:150-157` and `web/lib/verify/checks.ts:102-112`. The Python operational verifier is presently applied to sold and unsold auctions at `api/app/ops/restore_test.py:32,170-195`. The separate restore proof uses the wider verifier. I found no demonstrated production failure from this internal difference. BUG-224 remains relevant to the shared-vector promise.
- `api/app/log/public_log.py:83-98` includes the entire reveal entry on the first closed bids-only response. The UI filters it out of the displayed four bids at `web/components/bid-log/bid-history.tsx:79-80`. This departs from the spec's bids-only wording without demonstrating a fifth visible bid or an early disclosure. BUG-357.
- `web/components/bid-form/bid-form.tsx:95` creates the idempotency token on first confirmation. It is retained after an uncertain outcome. The timing differs from the spec's review-open wording without establishing duplicate acceptance.
- `api/app/auctions/closing.py:89-105` writes the notification rows but returns the publishing job alone. The minute sweep can still deliver these emails. Likewise, worker payment settlement does not immediately defer its returned email jobs. BUG-218 covers the latter. No duplicate email was established.
- The missing notification-construction check is an internal enforcement failure. The current production insertion sites are in `api/app/notify/queue.py:29-36` and `api/app/notify/due.py:61-71`. I did not find an actual production insertion outside them.
- The web route CSS and generator exceptions are accepted by the current checker despite the narrower written rules. See BUG-6. The tested route-file exception at Q5 remains visible in `bin/rules.py:101-104`.
- `api/app/payments/due.py:23-28` deliberately catches named provider failures and continues the due scan. This and the other named-handler departures need alignment with F26. I found no separate user harm from the convention itself.
- The most recent sort lacks an ordinary supporting `closed_at` index. There is no measured failed latency requirement attributable to it. BUG-340.
- The first payment account is established lazily. The same-account key trial in `docs/deploy.md:107` is an explicit pending check, not evidence it has passed.
- `api/app/seed/ratings.py:37-42` still creates reciprocal sample ratings. The product's actual rating writer at `api/app/accounts/ratings.py:19-34` correctly permits only buyers. The sample-only problem is BUG-248.
- The earlier worker-restart documentation issue has a present instruction at `docs/deploy.md:17` to restart every stopped process, including a worker that exits normally.
- Earlier BUG-279's backup wording is corrected in the present `README.md:186` and `docs/deploy.md:117`.
- The original missing public-log timing check was addressed in STR-35. Q2 and `web/lib/verify/checks.ts` provide verification evidence. It should not be reopened solely because the older BUG-193 exists.
- The approved Pillow exception remains narrowly scoped. The condition for withdrawing that exception requires current advisory information, which this review did not obtain.
- The trusted PRD's smaller-choice statement that an admin can also bid conflicts with REQ-11 AC2 and the explicit phase 2 direction to correct BUG-185. The implemented bid refusal at `api/app/routers/bids.py:42-47` follows the later, specific direction.
- I did not treat the absence of a chosen host, actual founder secret values, a signed launch checklist, prepared live event or externally published scorecard as missing code features.

## Not checked

1. **Production readiness on the founder's host.** Actual uptime, staging separation, database privileges, backup retention in R2, HTTPS, direct LISTEN connections, real email delivery, GitHub publication, real-time Sentry delivery and a real rollback require environment access. The instructions and production-like proofs do not establish those production outcomes.
2. **External payment behavior.** No actual Stripe account, webhook, replacement key or delayed-method session was used. The payment findings are based on the application paths and documented settings.
3. **The complete pre-change inventory.** Development evidence and the founder's ruling for the review copy exist. No independent evidence covered every external environment.
4. **The final web security scan.** The founder moved this from REQ-17 into their final review. No scan was performed or represented as passed in this read-only review.
5. **All screen and device comparisons.** The trusted mockup's role and state inventory was reviewed. No new screenshots, measured layout comparisons, interactive keyboard checks or cross-browser checks were made. CSS-only differences without the guide's required evidence remain for QA.
6. **Historical approval and migration discipline.** The final tree cannot alone establish that every merged revision remained unchanged, every locked-test alteration was approved, every relevant PR included its matching vector change, or every previous release met the one-release transition rule.
7. **Negative tool behavior without recorded evidence.** A successful lint, type or audit run does not prove the corresponding tool rejects intentionally bad input. Those individual promises remain marked not checked where no negative run or report was available.
8. **Exhaustive endpoint and permission coverage.** The route walker, cross-account proofs and broad regression suite are meaningful evidence. A complete endpoint-by-endpoint mapping to all promised permissions was not independently reconstructed.
9. **Founder launch approval.** The checklist at `docs/deploy.md:100-107` contains unfinished host and provider checks. No launch approval is inferred from this report.

The implementation has substantial passing evidence, including the pricing rules, immutable logs, repeated-event handling, load measurements and production-like recovery. The outstanding `now` findings prevent a passing final-review verdict.
