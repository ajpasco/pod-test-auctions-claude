role: final-qa
story: requirements-19-23
provider: codex
model: gpt-6.3-astra
effort: medium
sandbox: full
started: 2026-12-30T23:51:08Z
finished: 2026-12-31T00:00:07Z
exit: 0
commit: b18156a4ea2265e4916883811200bf1c4c688e0a
tokens: input=4883398 cached=4793412 cache_write=0 output=15836
turns: 1
cost_usd: 3.27
verdict: pass
commits:
tests: passed=430 failed=0 command="node --conditions=react-server --test web/tests/{fingerprints,verify,live}.test.ts and selected pytest suites listed below"
screenshots: .pod/screenshots/requirements-19-23/admin1280.png .pod/screenshots/requirements-19-23/admin390.png .pod/screenshots/requirements-19-23/adminLot1280.png .pod/screenshots/requirements-19-23/adminLot390.png .pod/screenshots/requirements-19-23/before1280.png .pod/screenshots/requirements-19-23/before390.png .pod/screenshots/requirements-19-23/bids1280.png .pod/screenshots/requirements-19-23/bids390.png .pod/screenshots/requirements-19-23/cap1280.png .pod/screenshots/requirements-19-23/cap390.png .pod/screenshots/requirements-19-23/closedReceipt1280.png .pod/screenshots/requirements-19-23/closedReceipt390.png .pod/screenshots/requirements-19-23/closedRefusal1280.png .pod/screenshots/requirements-19-23/closedRefusal390.png .pod/screenshots/requirements-19-23/corrected1280.png .pod/screenshots/requirements-19-23/corrected390.png .pod/screenshots/requirements-19-23/disconnectReceipt1280.png .pod/screenshots/requirements-19-23/disconnectReceipt390.png .pod/screenshots/requirements-19-23/disconnectRefusal1280.png .pod/screenshots/requirements-19-23/disconnectRefusal390.png .pod/screenshots/requirements-19-23/events1280.png .pod/screenshots/requirements-19-23/events390.png .pod/screenshots/requirements-19-23/extension1280.png .pod/screenshots/requirements-19-23/extension390.png .pod/screenshots/requirements-19-23/listings1280.png .pod/screenshots/requirements-19-23/listings390.png .pod/screenshots/requirements-19-23/movedAgain1280.png .pod/screenshots/requirements-19-23/movedAgain390.png .pod/screenshots/requirements-19-23/notices1280.png .pod/screenshots/requirements-19-23/notices390.png .pod/screenshots/requirements-19-23/notices740.png .pod/screenshots/requirements-19-23/notices741.png .pod/screenshots/requirements-19-23/opened1280.png .pod/screenshots/requirements-19-23/opened390.png .pod/screenshots/requirements-19-23/outbid1280.png .pod/screenshots/requirements-19-23/outbid390.png .pod/screenshots/requirements-19-23/own1280.png .pod/screenshots/requirements-19-23/own390.png .pod/screenshots/requirements-19-23/profile1280.png .pod/screenshots/requirements-19-23/profile390.png .pod/screenshots/requirements-19-23/public1280.png .pod/screenshots/requirements-19-23/public390.png .pod/screenshots/requirements-19-23/range1280.png .pod/screenshots/requirements-19-23/range390.png .pod/screenshots/requirements-19-23/receiptOffline1280.png .pod/screenshots/requirements-19-23/receiptOffline390.png .pod/screenshots/requirements-19-23/refused1280.png .pod/screenshots/requirements-19-23/refused390.png .pod/screenshots/requirements-19-23/refusedOffline1280.png .pod/screenshots/requirements-19-23/refusedOffline390.png .pod/screenshots/requirements-19-23/second1280.png .pod/screenshots/requirements-19-23/second390.png .pod/screenshots/requirements-19-23/seller1280.png .pod/screenshots/requirements-19-23/seller390.png .pod/screenshots/requirements-19-23/stale1280.png .pod/screenshots/requirements-19-23/stale390.png .pod/screenshots/requirements-19-23/tampered1280.png .pod/screenshots/requirements-19-23/tampered390.png .pod/screenshots/requirements-19-23/tie1280.png .pod/screenshots/requirements-19-23/tie390.png .pod/screenshots/requirements-19-23/unsold1280.png .pod/screenshots/requirements-19-23/unsold390.png .pod/screenshots/requirements-19-23/verify1280.png .pod/screenshots/requirements-19-23/verify390.png .pod/screenshots/requirements-19-23/visitor1280.png .pod/screenshots/requirements-19-23/visitor390.png .pod/screenshots/requirements-19-23/watches1280.png .pod/screenshots/requirements-19-23/watches390.png
---
Conflicts: none

## Requirements 19–23

Pass under the final-QA rule. One medium release finding, no now finding and no wholly unchecked criterion. Partial coverage is identified below. This is not release approval.

I ran bin/setup, bin/sample-admin, bin/sample-data and bin/dev on ports 20230–20232. The assigned test DB contained old fixtures, so I preserved it as pod_requirements_19_23_prior2351 and recreated pod_requirements_19_23. I used sample sessions, headless Chromium at 1280 and 390 and only local service doubles. I added 101 synthetic auctions with the app's scheduling, bidding and sample clock functions, watches and sample photos, plus one no-bid auction. I advanced test deadlines as described in README. Screenshot stems below refer to both widths unless numbered. Browser offline mode alone left sockets open. The disconnect pictures show an actual Playwright WebSocket close.

|REQ.AC|Promise|Verdict|Proof|
|---|---|---|---|
|19.1|Zero first link, lowercase prior hash concatenated with sorted compact JSON, SHA-256|met|Independent Python recomputation matched every link of the 266 original entries in 15 exports and subsequent bids, extension, cancellation and close.|
|19.2|Each body has lot, seq, kind, data. Reject mixed lots and wrong displayed lot|met|Rehashed exactly these four fields. Changing file lot 1254 to 1255 yielded Python failed=['chain'] and CLI “Fail  Entries are unbroken and in order”. Node passed “a clean log of another lot is refused” and “an entry that names another lot fails the chain at that entry”.|
|19.3|19 sample hashes and codes in both test readers, own format in app|met|verify shows own-format 1254 in Chromium. cmp found the sample identical to the vector. test_sample.py and fingerprints.test.ts reproduced all 19 hash/code pairs.|
|19.4|Bid number, hyphen and first 12 fingerprint characters|met|All exported bids matched, including tie 48-e666e86abb39.|
|19.5|Same calculation in writer, both checkers, vectors, marking, tamper tool and CLI before verifier/publication|partly|Save log downloaded lotline-1254.json. Python, Chromium and CLI gave Bidder 4, 78000 cents and fingerprint 005f1bd932f2231c21e9b4bf69ca7bc98c5cca258c94d1bba5bc52c72a855173. bin/tamper 1254 maximum 6 460 produced “Bid 6 doesn’t match its seal.” and chain Fail (tampered). Shared vectors passed in Python and Node. Commit 6937419 contains both the formula and separate verifier, before public copy STR-37. No separate earlier shipment established. bin/verify-all exited 1 naming bid 6, with 5001, 5500 and 5002 passing.|
|19.6|Before shipping inventory every environment, stop for nondev records, rebuild development and sample data|partly|Fresh rebuild and bin/log-inventory gave “Log entries: 266”, “Closed auctions: 2”, “Published fingerprints: 0”. PRD 333–335 approves review as development. Founder should supply the historical inventory and rollout record. No live access.|
|20.1|code on each bid|met|All bid entries passed exact code comparison including new bids.|
|20.2|start throughout, check opened, price live or sold in cents and otherwise empty|met|Start/price pairs 1308 1000000/12850000 then 13150000, 1254 40000/78000, 1312 90000/null, 1249 4500/null, 5002 10000/null. CLI rejected start +1. See before, tie, verify.|
|20.3|Reject wrong code naming bid and wrong sold price|met|CLI exit 1 “Check failed at bid 1.” for 1-000000000000 and “Fail  The rules give the same winner and price” for 78001.|
|20.4|Word status, no closed flag or step, cents, one ordered event list|met|Observed scheduled, live, sold, unsold, cancelled. 5004 opened,bid,bid,extended and 5001 opened through revealed,closed.|
|20.5|Consistent price, status and entries during change|met|45 file reads straddling a confirmation on 5004 gave only “live 10000 opened,bid” and “live 12500 opened,bid,bid,extended”. Sold 5001 ended at 15500 matching closedReceipt.|
|21.1|Profile price, count, status, time within 1 s, 24 and back/next|met|Stuttgart Garage 1308 $129,000/48 to $129,500/49 by 450 ms check, Live and ticking. 24 links, page 1 → 2 → 1 of 5 (profile).|
|21.2|Same live list behavior on watches, bids, listings|met|All three showed $129,500 at same check, ticking times, count where displayed. 24 links each, next and previous worked (watches, bids, listings).|
|21.3|Unpaged watches and bids return everything for rollback|met|GET /api/watches and /api/my-bids as Priya returned page null, 102/102 and 103/103 respectively.|
|21.4|Receipt and refusal stay live, label last known on disconnect, never stale|partly|disconnectReceipt and disconnectRefusal show Reconnecting, Last known bid and Last known end. closedReceipt and closedRefusal show sold state. F1 below.|
|21.5|Soonest 100 standings and outbid alerts above 100|met|Settings received 100 standing frames through 5098. Outbidding #100 changed standing and showed toast after 500 ms. #101 produced bell only, no standing or toast (cap).|
|22.1|Accepted but behind, truthful heading and message, no higher-maximum claim|met|tie shows “Bid accepted” and “1989 Porsche 911 Turbo · Bid 48. Another bidder is still ahead.” as in b-accepted-out. Also saw same sentence for a strictly lower maximum on 5000.|
|22.2|1308 $128,500, $500 step, equal $129,000 loses at $129,000|met|before and tie. Priya reviewed and confirmed default, got outbid and Raise bid.|
|23.1|Bell named Notifications before account after search, signed in including admin|partly|admin, adminLot, listings, bids, watches, events and outbid show sampled headers. One visible bell each on /, /verify, /sell, /my-bids, /watchlist, /my-listings, /settings, /profiles/5, /orders/1 and all four admin sections. Did not traverse every dynamic route.|
|23.2|Red dot plus accessible new name|met|rgb(244, 66, 35) and “Notifications, new” after outbid, then “Notifications” after opening.|
|23.3|Open list and follow notice to affected lot|met|Theo selected first Porsche notice from Settings, landed on /lots/1308 (notices).|
|23.4|Outbid, ending, won/lost, sold/unsold, unpaid, received, removed regardless of email, exclude account mail|met|notices, events, seller, unsold. Saw all nine kinds including buyer and seller sandbox payment and both removal recipients. Setting outbid email off gave notice 280 with skipped_at populated. The running API tests for link email exclusion and confirmation with no dot passed.|
|23.5|20 newest first with event, lot, time|met|Theo's panel had 20 links, latest 1308 first, then earlier Eames notices with date, local time and EST (notices).|
|23.6|Opening marks through newest shown, later stays new|met|Priya opened panel, name cleared, 5098 arrived while open and name returned to Notifications, new (cap).|
|23.7|Empty message|met|admin shows “No notices yet.”|
|23.8|No visitor bell|met|Zero bell buttons on unsigned profile and 1254 (verify).|
|23.9|Bidder outbid/won/lost within 1 s, others within minute or on refocus|partly|Outbid at 483 ms from confirm. Won, lost and sold bells new 534 ms after 5001 deadline. Both removal records at 600 ms check. Unpaid on next sweep, received at 900 ms, unsold reached open panel. Focus fallback not isolated.|
|23.10|741+ anchored, ≤480 high, scroll, ≤740 full width below header, Escape restores focus, outbid toast remains|met|notices741 panel x249 width380 right629 same as bell. At 1280 right1138.89. Height480, content1622, scrollTop500. notices740 x0 y79 width740, 390 x0 y66 width390. Escape activeElement was bell. outbid shows independent alert.|

## Action and privacy matrix

Each column concerns the target account's data. Other roles may use their own account where eligible. Read requests used ordinary separate local accounts. I did not replay private writes under other identities or attempt to defeat access controls. Existing API tests additionally exercised signed-out, other-account and role denials.

|Action|Signed out|Other account|Owner|Admin|Seller of lot|Evidence|
|---|---|---|---|---|---|---|
|View profile, public prices, save log or check public receipt|yes|yes|yes|yes|yes|Unsigned profile, verify and file reads|
|Read unrevealed maximum while live|no|no|own only|no|no|Sealed history vs tie and bids, no revealed entry in live export|
|Read watchlist|no|no|yes|no|no|401 and visitor sign-in redirect, Garage/admin 0 vs Priya 102|
|Read My bids and live standing|no|no|yes|no|no|401, Garage 12, admin 0, Priya 103 and private frames|
|Read My listings|no|no|yes|no|own|401, Garage 103, admin and Priya 0|
|Read personal receipts|no|no|yes|no|no|401, Garage 96, admin 0, Priya 107|
|Place a bid and issue receipt while live|no|no on behalf|confirmed eligible bidder|no|no|tie, public, own and adminLot. Seller, admin, visitor, suspended and unconfirmed API refusals passed.|
|Read private refusal and entered amount|no|no|yes|no|no|refused in Maximiliana's browser only|
|Receive or list notices|no|no|yes|own only|own only|401, admin empty, separate buyer and seller texts for 5002|
|Mark notices seen|no|no|yes|own only|own only|Opening panel cleared new indicator for that reader. Later events remained new.|

## F1 · Reviewing again after a refusal brings back an obsolete price

Already filed: BUG-152 (same stale minimum and review price, reproduced here after a refusal).

Severity: medium
Category: core-flow
Breaks: REQ-21 AC4 “They never show a price as current that is not.” REQ-3 AC5 requires current price plus an increment.
Chance: occasional. Another bid arrives while a bidder is correcting a refusal.
Proof: seen. Review $129,500 on 1308, let Theo bid $131,000, then confirm the lower bid. Priya bids $140,000. The refusal now says “Current bid $131,500 · 50 bids” but still offers “Enter $130,000 to $1,000,000.” Enter $130,000 and Review bid. Expected minimum $132,000. Actual “Current bid $129,500” with Confirm bid enabled. See refused, range, corrected. Repeated on 5001 after reconnect, $155 reverted to $125 (movedAgain and stale). Confirm refused again and corrected the minimum to $160. No invalid bid saved.
Flow: broken. The live amount moves backwards during review with no warning. No visible cue to recover before confirming.
Live with it: no (MISLED). Bidders make decisions using an outdated price and allowed range.
When: release

## Notes

After drafting the table I checked STR-35, 37, 61, 63, 64, 70 and 71. A late bid on 5005 updated the open receipt to $155, 3 bids and 1m 59s at the 500 ms check (extension). Page 2 updated 5030 to $125, 2 bids and Outbid (second). My listings changed 1312 from Scheduled to Live without a bid count (opened). Page 99 returned zero items with total 103 on all four list endpoints. The browser received {"notices":true} separately from standing.

Node ran 136 checks. On a separate local test database pod_requirements_19_23_checks2351 I ran python -m pytest -q from api for tests/log, tests/notify/test_notices.py, tests/live/test_notices_live.py, tests/listings/test_watches.py, tests/listings/test_my_listings.py, tests/auctions/test_my_bids.py and tests/accounts/test_profiles.py (261 passed), then tests/auctions/test_bidding.py (33 passed). These covered 24+6 pagination, the seen watermark boundaries, other-account isolation, rollback, two API instances and account mail exclusions. The last suite logged local telemetry retries after the stand-in stopped. No suite failed. The intentional changed-log failure was a separate manual check.

The founder should confirm the historical environment inventory before release. I verified the local rebuild only. The role matrix uses ordinary account journeys and existing integration tests. I did not independently replay every denied write across identities. The original assigned database name was restored after shutdown. The QA data, including the intentionally altered local sample, is isolated under pod_requirements_19_23_run2351. No application or test edits, commits or pushes.
