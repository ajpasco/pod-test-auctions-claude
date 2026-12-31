role: final-qa
story: requirements-16-18
provider: codex
model: gpt-6.3-astra
effort: medium
sandbox: full
started: 2026-12-30T23:32:15Z
finished: 2026-12-30T23:49:35Z
exit: 0
commit: b18156a4ea2265e4916883811200bf1c4c688e0a
tokens: input=10845209 cached=10720591 cache_write=0 output=25004
turns: 1
cost_usd: 6.29
verdict: changes
commits:
tests: passed=212 failed=0 command="Selected proof scripts via uv run, completed isolated or recovered runs only. Initial failures and manual restore below."
screenshots: .pod/screenshots/requirements-16-18/admin-1280.png .pod/screenshots/requirements-16-18/admin-390.png .pod/screenshots/requirements-16-18/after-minute-1280.png .pod/screenshots/requirements-16-18/after-minute-390.png .pod/screenshots/requirements-16-18/cancelled-1280.png .pod/screenshots/requirements-16-18/cancelled-390.png .pod/screenshots/requirements-16-18/custom-1280.png .pod/screenshots/requirements-16-18/custom-390.png .pod/screenshots/requirements-16-18/ended-1280.png .pod/screenshots/requirements-16-18/ended-390.png .pod/screenshots/requirements-16-18/fast-1280.png .pod/screenshots/requirements-16-18/fast-390.png .pod/screenshots/requirements-16-18/invite-near-1280.png .pod/screenshots/requirements-16-18/invite-near-390.png .pod/screenshots/requirements-16-18/invite-past-1280.png .pod/screenshots/requirements-16-18/invite-past-390.png .pod/screenshots/requirements-16-18/invite1-1280.png .pod/screenshots/requirements-16-18/invite1-390.png .pod/screenshots/requirements-16-18/invite20-1280.png .pod/screenshots/requirements-16-18/invite20-390.png .pod/screenshots/requirements-16-18/invite21-1280.png .pod/screenshots/requirements-16-18/invite21-390.png .pod/screenshots/requirements-16-18/limit-1280.png .pod/screenshots/requirements-16-18/limit-390.png .pod/screenshots/requirements-16-18/limit-panel-1280.png .pod/screenshots/requirements-16-18/limit-panel-390.png .pod/screenshots/requirements-16-18/maximum-1280.png .pod/screenshots/requirements-16-18/maximum-390.png .pod/screenshots/requirements-16-18/maximum-panel-1280.png .pod/screenshots/requirements-16-18/maximum-panel-390.png .pod/screenshots/requirements-16-18/member-1280.png .pod/screenshots/requirements-16-18/member-390.png .pod/screenshots/requirements-16-18/mine-1280.png .pod/screenshots/requirements-16-18/mine-390.png .pod/screenshots/requirements-16-18/moved-1280.png .pod/screenshots/requirements-16-18/moved-390.png .pod/screenshots/requirements-16-18/network-1280.png .pod/screenshots/requirements-16-18/network-390.png .pod/screenshots/requirements-16-18/own-1280.png .pod/screenshots/requirements-16-18/own-390.png .pod/screenshots/requirements-16-18/own-panel-1280.png .pod/screenshots/requirements-16-18/own-panel-390.png .pod/screenshots/requirements-16-18/receipt-1280.png .pod/screenshots/requirements-16-18/receipt-390.png .pod/screenshots/requirements-16-18/scheduled-1280.png .pod/screenshots/requirements-16-18/scheduled-390.png .pod/screenshots/requirements-16-18/session-ended-1280.png .pod/screenshots/requirements-16-18/session-ended-390.png .pod/screenshots/requirements-16-18/suspended-1280.png .pod/screenshots/requirements-16-18/suspended-390.png .pod/screenshots/requirements-16-18/suspended-panel-1280.png .pod/screenshots/requirements-16-18/suspended-panel-390.png .pod/screenshots/requirements-16-18/timeout-1280.png .pod/screenshots/requirements-16-18/timeout-390.png .pod/screenshots/requirements-16-18/twenty-1280.png .pod/screenshots/requirements-16-18/twenty-390.png .pod/screenshots/requirements-16-18/unconfirmed-1280.png .pod/screenshots/requirements-16-18/unconfirmed-390.png .pod/screenshots/requirements-16-18/unconfirmed-panel-1280.png .pod/screenshots/requirements-16-18/unconfirmed-panel-390.png .pod/screenshots/requirements-16-18/visitor-1280.png .pod/screenshots/requirements-16-18/visitor-390.png .pod/screenshots/requirements-16-18/visitor-invite-1280.png .pod/screenshots/requirements-16-18/visitor-invite-390.png
---
Conflicts: none

# Final QA for REQ-16 through REQ-18

Tested b18156a4ea22 locally. I reset pod_requirements_16_18 after finding old sample data, ran the application migration round trip, bin/setup, bin/sample-admin, bin/sample-data and bin/dev. Chromium ran at 1280 and 390 CSS pixels. Screenshot names below stand for both widths in .pod/screenshots/requirements-16-18/. All accounts and services were local samples. I inspected email drafts without sending them.

## Requirements

|Criterion|Promises|Verdict and evidence|
|---|---|---|
|16.1|Server checks rights on each action|partly — authenticated bids and invites saved, suspended and unconfirmed bids returned 403, own bid 403, admin/member/visitor UI restrictions below. Full direct access checks outstanding.|
|16.2|20 bids per rolling 60 s, 20 invites/day, both messages|met — Garage lot 1301 bids 1–20 HTTP 201, #21 429 “You're bidding too fast. Wait a minute and try again.” Bid count 17→37, then 38 after a minute. Admin sent 20 new invites (201), #21 429 “You've sent 20 invites today. Try again tomorrow.” Exactly 20 matching database rows and 20 in bin/sent-mail. The burst crossed a minute boundary (23:34:56.156–23:35:07.902 UTC). Aging the first invite to 23h59m still gave 429, then 24h01m gave 201 and one new email. See twenty, fast, after-minute, invite1/20/21 and invite-near/past.|
|16.3|No secrets in code, browser or logs, scans every change and no high findings at release|not checked — workflow names Gitleaks and lint, but release CI and secret clearance require the founder's release checks.|
|16.4|p95 pages ≤2s, accepted and refused bids ≤500ms, search ≤1s at 100k|met — 16,442 page responses, p95 63.59 ms, all 13 page types passed. Accepted bid p95 44 ms and refused p95 181 ms. Search p95 37 ms.|
|16.5|1,000 watchers, 50 bids/s, no loss, ≤1s updates|met — close: 26 passed, 0 failed. 1,000 watchers, 3,000 bids in 60s. All 2,996 accepted accounted for, p95 44 ms. Four refusals, p95 181 ms. Each acceptance extended, final end +120s. 2,966,040 updates to continuous watchers, slowest 266 ms. Reconnect checks passed.|
|16.6|Accepted bids survive restart and deploy|met — restart 13/13, verified two pre-stop bids. Deploy traffic accepted 251/251, then bid 252 appeared at $26,200 without a reload.|
|16.7|Daily backup, prelaunch and monthly restore, reversible migrations|met locally — worker took new nightly dump after previous one was aged 24h. ops_runs showed restore_test passed at 23:38:00.788 UTC. Fresh restore below. Application upgrade, downgrade base and upgrade heads returned 0008 and procrastinate_0043. Founder allows backup reversal for Procrastinate. Cadence was simulated, not a month of observation.|
|16.8|No downtime deploy and rollback ≤10 min|met — deploy: 18 passed, 0 failed. 646 pages and 251 accepted bids without failures. Open page reconnected without reload. Rollback in 13.7s.|
|16.9|Only HTTP 200 healthy, team alerted within 5 min, IDs on both servers, no other personal data, email masking|partly — web and API /healthz and API /healthz/worker each returned 200 {"status":"ok"}. After stopping the local worker, its health returned 200 at 21s since heartbeat, then 503 {"status":"failing"} at 34s, back to 200 after restart. A failing fixture exposed a status-code defect. No real team alert sent. See F1, F2 and F4.|
|16.10|Refuse production start with missing settings|met — unconfigured API stopped with “Settings missing, empty or not valid” and 21 setting names. Removing each required value individually also gave 21/21 refusals. Built web container exited with “Settings missing or empty: APP_HOST, API_HOST, API_INTERNAL_URL, SENTRY_DSN_WEB”. All five individual empty-setting launches including RELEASE_COMMIT also stopped.|
|16.11|Single separate verifier command per closed lot before launch|met locally — bin/verify-all printed “Pass: lot 1249 (unsold)” and “Pass: lot 1254 (sold)” for the complete fresh closed set. Founder must repeat on launch data.|
|17 overall|Publish scripts and full results including failures. No failures at launch|partly — proof/ contains scripts and results for all five suites including two earlier failed auction runs and a later pass. Current launch publication and sign-off remain outstanding.|
|17.1|200 bids, 50 accounts in last second, one correct winner, extensions and cutoff|met — rush: 72 passed, 0 failed. 54 accepted, Bidder 27 won at $4,976 with $4,998.25 against $4,951.|
|17.2|Stop at close, restart, one close and one email each to winner and seller|met — restart: 13 passed, 0 failed. Two bids verified after restart, Bidder 2 at $155.|
|17.3|Direct seller bid rejected without log entry|met — seller: 12 passed, 0 failed. Price, entries and bid count unchanged on lot 2003.|
|17.4|Same event three times, one record, fee and proceeds to cent|met — fresh repeated: 20 passed, 0 failed. Three copies, one processed event, one paid order, $123.50 = $6.18 fee + $117.32 seller proceeds. One email per party. See mixed-run caveat below.|
|17.5|Changed bid fails on same entry on page and standalone|met — tampered: 10 passed, 0 failed. Lot 2004 “Bid 1 doesn’t match its seal.” Log marked “Bid 1 · Bidder 1 $205 No match”.|
|17.6|Cross-account refusals, public access, resized photo exception|not checked — published 27ad8f4 cross_account: 558 passed, 0 failed. Historical only. Founder needs independent authorized access review on current build.|
|17.7|1,000 watchers, ~3,000 bids in 60s, accepted/refused counts and times, extensions, +120s close, integrity, ≤1s updates and p95 accepted ≤500ms|met — close: 26 passed, 0 failed. 1,000 watchers, 3,000 bids in 60s. All 2,996 accepted accounted for, p95 44 ms. Four refusals, p95 181 ms. Each acceptance extended, final end +120s. 2,966,040 updates to continuous watchers, slowest 266 ms. Reconnect checks passed.|
|17.8|100k listings, p95 search ≤1s|met — search: 7 passed, 0 failed. 100,004 listings, 28,105 answers, p95 37 ms, max 178 ms, zero failed.|
|17.9|Restore newest ≤24h backup into fresh environment, start app and verify every log and closed result|met by manual recovery — 216,653-byte backups/2026-12-30T23-40-00Z.dump, age 0.00 h. See restore evidence below.|
|17.10|Break release, recover within 600s and retain all accepted bids|met — 14 passed, 0 failed on isolated retry. Working 13.7s after bad release took traffic, 48 accepted, 48 logged and stored, 14 expected failures during outage. First harness run stopped on conflicting Docker port bindings. Applied isolated network settings to nested Compose calls too.|
|18.1|Report every server refusal|met — own 403, scheduled/cancelled/ended 409, unconfirmed/suspended 403, fast 429, moved/maximum/limit 422. Each had Report a problem and the address. See corresponding screenshots and fixture notes.|
|18.2|Configured support address visible as copyable text|met — support@example.com from checks/env.sh appeared as separate text and mailto destination across the refusals, including fast, moved and ended (mockup b-fast, b-moved, b-ended). A second launch with SUPPORT_EMAIL=desk1618@example.com changed both. See custom.|
|18.3|No report on ambiguous failure or replacement panels|met — aborted bid POST showed “That didn't go through. Try again.” No report there or on own, unconfirmed, suspended, maximum or limit panels. Holding the request for 10.6s gave the same message. Signing out in another tab before confirming gave 401, sign-in and zero mailto links. See network, timeout, session-ended and *-panel.|
|18.4|Email app link, exact subject, lot number/title, time, visible reason, no maximum|partly — inspected mailto links, including “Refused bid on lot 1301” and “Refused Dec 30, 6:35 PM EST: You're bidding too fast. Wait a minute and try again.” with title and no $20,500. F3 covers the exception. The custom fixture encoded Café & Vélo with %26 for the ampersand and %0D%0A before à Paris. No external mail app launched.|

The founder removed 17.11. Before launch, the founder should confirm the release scan results, arrange the independent access checks, verify delivery of the real team alert within five minutes and publish a clean full proof run alongside any failures.

## Who may act

Each cell describes permission, not a claim of exhaustive testing. Owner means owner of the data or listing specified. A member can be both a seller and a bidder.

|Action|Signed out|Another member|Owner|Admin|Suspended / unconfirmed|Observed|
|---|---|---|---|---|---|---|
|Place or raise on live lot within limits|No|Yes as self|Listing seller no|No|No / no|visitor, receipt, own-panel, admin, suspended, unconfirmed|
|Bid before opening, after close/cancel or above cap or pace|No|No|No|No|No|scheduled, ended, cancelled, limit, maximum, fast|
|Read active private maximum and personal bid list|No|No|Bidder yes|No|Own only|mine and receipt. Seller saw sealed bids.|
|Send invite and see invited email|No|No|Member no|Yes within limit|Non-admin no|member and visitor-invite showed Page not found. invite20 and invite21.|
|Compose report of own sent refusal|No without refusal|Only own|Only own|Only own refusal|Yes on sent refusal|Local draft only, no support POST.|
|Read public lots and sealed log, verify closed results|Yes|Yes|Yes|Yes|Yes|visitor, bin/verify-all|
|Read draft|No|No|Seller|No|Own only|17.6 outstanding.|
|Read unpublished original photo|No|No|Seller|No|Own only|17.6 outstanding. Exact resized URL is exempt.|
|Change listing|No|No|Seller only subject to listing state|No owner edit|No sell|17.6 outstanding. Public resized URL exception applies.|
|Read order|No|No|Buyer or seller|No as admin|Own order|17.6 outstanding.|
|Start payment before deadline|No|No|Buyer only|No as admin|Suspended buyer may pay|Local payment proof only.|
|Settle payment event|No|No|No|No|No|Provider only. See 17.4.|
|Read email|No|No|Self|Yes|Self|17.6 outstanding.|
|Read settings|No|No|Self|No|Self|17.6 outstanding.|
|Change account settings|No|No|Self|No as admin|Self|17.6 outstanding. Admin may read emails.|
|Run backup|No|No|No|No|No|Operator only in local proof environment.|
|Restore backup|No|No|No|No|No|Operator only in local proof environment.|
|Deploy|No|No|No|No|No|Operator only in local proof environment.|
|Roll back|No|No|No|No|No|Operator only in local proof environment.|

I did not attempt cross-account request replay or security scans. The negative server matrix beyond the ordinary product flows remains unverified.

## Findings

### F1 — Both servers log email-shaped text

Already filed: BUG-195 covers web logging. The API also retained the address. I rate this higher because both servers retained the literal address in a running application.

Breaks: REQ-16 AC9 “logged text shaped like an email address is replaced with "[email]"”.
Chance: normal. A request with email-shaped text in the path is logged automatically.
Proof: seen. GET /qa16@example.com on both servers returned 404. Exact output below. A direct invocation of the web production log formatter also retained the address outside a URL.
Flow: broken. Operators cannot rely on redaction. No workaround after logging.
Live with it: no (PRD). The logs retain the address. The test used invented data and did not establish third-party access.
When: now
Severity: critical
Category: prd

```text
 GET /qa16@example.com 404 in 27ms (next.js: 4ms, proxy.ts: 1.3ms, application-code: 22ms)
{"time": "2026-12-30T23:36:17.721278+00:00", "level": "info", "logger": "app.requests", "message": "request", "request_id": "3a27166f-9ee4-4421-bafc-6232cdc8676b", "user_id": null, "method": "GET", "path": "/qa16@example.com", "status": 404, "ms": 0}
{"time":"2026-12-30T23:35:42.656Z","level":"error","message":"Delivery to qa16@example.com failed"}
```

### F2 — Signed-in web request lacks user ID

Already filed: BUG-195. I rate it higher because attribution fails on an ordinary signed-in request and cannot be recovered from the web line.

Breaks: REQ-16 AC9 “the server and the front end's server both log the signed-in user's ID”.
Chance: normal. Sign in as Garage and open lot 1308.
Proof: seen. API line below identifies user 5. Web output omits it. web/proxy.ts adds a request ID only, and web/lib/log.ts and web/instrumentation.ts do not add user identity.
Flow: broken. No way to recover the user from that web line alone.
Live with it: no (PRD). Operators lose attribution for the web request.
When: now
Severity: critical
Category: prd

```text
{"time": "2026-12-30T23:36:53.823597+00:00", "level": "info", "logger": "app.requests", "message": "request", "request_id": "8c64bb47-7abe-49fc-bb04-06472ddd2d02", "user_id": 5, "method": "GET", "path": "/api/lots/1308", "status": 200, "ms": 31}
 GET /lots/1308 200 in 76ms (next.js: 5ms, proxy.ts: 1.7ms, application-code: 69ms)
```

### F3 — Report draft identifies the leader's sealed maximum

Already filed: BUG-213. I rate this medium because a second window is needed and the generated text breaks the privacy requirement.

Breaks: REQ-18 AC4 “It leaves out the maximum, because no one else may see a maximum before the close”. REQ-3 AC9 requires the on-screen wording.
Chance: occasional. Keep a $175,432 review open, raise to $1,000,000 in a second window as Priya, then confirm the older review.
Proof: seen. HTTP 422 on live lot 1308. Decoded link below and maximum screenshots. The rejected amount is omitted but the wording explicitly identifies the already accepted maximum. Unlike the public cap message in limit, the price was only $150,500 here.
Flow: broken. The generated report includes private information by default. No message was sent. A bidder could manually omit the sentence when composing to the visible address.
Live with it: no (PRD). A bidder sending the prepared text tells support a sealed maximum without adding it. Preserve the warning on screen and use a nonnumeric explanation in this draft.
When: release
Severity: medium
Category: prd

```text
mailto:support@example.com?subject=Refused bid on lot 1308&body=Lot 1308, 1989 Porsche 911 Turbo.
Refused Dec 30, 6:35 PM EST: Your maximum is already $1,000,000, the highest allowed.
```

### F4 — Deployment health check accepts 204 and 302

Already filed: BUG-196. Rated higher here because the deployment check gives a false success to the operator.

Breaks: REQ-16 AC9 “it counts as healthy only when it answers exactly 200.”
Chance: normal. An operator runs bin/live-check against a deployment whose health URL redirects or responds with no content.
Proof: seen. I used a local HTTP fixture on IPv6 loopback for both hosts. Each health URL returned the specified status. The closed catalog returned valid empty JSON. 200 exited 0, 503 exited 1, but both 204 and 302 exited 0 with this exact output.
Flow: broken. A failed deployment can be reported healthy. The proof containers' own strict checks do not change this command's result.
Live with it: no (MISLED). The operator receives a false all-clear.
When: now
Severity: high
Category: deploy
Workaround: Read the three HTTP status codes directly with curl -w '%{http_code}'. tried

```text
Healthy: http://[::1]:20189/healthz
Healthy: http://[::1]:20189/healthz
Healthy: http://[::1]:20189/healthz/worker
No auction has closed, so there is no bid log to verify.
```

## Restore evidence

Docker exhausted its automatic network ranges. I used dedicated local subnets, running proof scripts directly without publishing results. The nested restore command lost its subnet setting when recreating the network (11 passed, 1 environment failure). I took the exact downloaded dump into a new Compose network, fresh PostgreSQL 19 container and empty database. pg_restore --exit-on-error succeeded. Both migration heads were present. Web, APIs and worker started, and API and worker health each returned 200. I downloaded each of the six restored logs via the API and ran tools/verifier/verify.mjs separately. Lots 2001 sold and 2002 unsold each returned “Result verified.” Lots 2003 and 2004 live, 2005 scheduled and 2006 cancelled each returned “Entries verified.” This covers AC9, though the full automated restore script still needs a clean run for publication. The local development shell lacks pg_dump. The operations container includes the required PostgreSQL 19 tools.

## Notes

The 212 checks count the final completed rush, restart, seller, tampered, repeated, search, pages, close, rollback and deploy runs. They exclude the manual restore and the browser matrix. The first payment run shared a database with 100,000 search fixtures while the load script ran. It reported “repeated: 15 passed, 5 failed.” It still stored one event. The database later showed payment processed at 23:44:15 UTC and two payment notices sent at 23:45:52. The worker was retrying publication for artificial search lots with no logs. I reran repeated separately as the normal proof setup does. I stopped the optional concurrent-event script before its result, along with the redundant queued load run. No independent conclusion about payment speed under combined load.

I staged server state between Review and Confirm for lot 1302 (seller bidder slot, scheduled, cancelled, sold, confirmation and suspension), then restored live bidding. Bid count stayed 8. Initial changes to a listing owner or cached price alone were inconsistent fixtures and were excluded. Normal concurrent bids on 1308 produced the price and maximum cases. No application code or locked tests changed.
