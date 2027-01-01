role: final-qa
story: requirements-4-7
provider: codex
model: gpt-6.3-astra
effort: medium
sandbox: full
started: 2026-12-30T23:01:55Z
finished: 2026-12-30T23:12:36Z
exit: 0
commit: b18156a4ea2265e4916883811200bf1c4c688e0a
tokens: input=6834873 cached=6748201 cache_write=0 output=19164
turns: 1
cost_usd: 4.16
verdict: changes
commits:
tests:
screenshots: .pod/screenshots/requirements-4-7/accepted1280.png .pod/screenshots/requirements-4-7/accepted390.png .pod/screenshots/requirements-4-7/admin1280.png .pod/screenshots/requirements-4-7/admin390.png .pod/screenshots/requirements-4-7/afterEnd1280.png .pod/screenshots/requirements-4-7/afterEnd390.png .pod/screenshots/requirements-4-7/apiDown1280.png .pod/screenshots/requirements-4-7/apiDown390.png .pod/screenshots/requirements-4-7/atEnd1280.png .pod/screenshots/requirements-4-7/atEnd390.png .pod/screenshots/requirements-4-7/badInput1280.png .pod/screenshots/requirements-4-7/badInput390.png .pod/screenshots/requirements-4-7/beforeNew1280.png .pod/screenshots/requirements-4-7/beforeNew390.png .pod/screenshots/requirements-4-7/beforeWatch1280.png .pod/screenshots/requirements-4-7/beforeWatch390.png .pod/screenshots/requirements-4-7/browse1280.png .pod/screenshots/requirements-4-7/browse390.png .pod/screenshots/requirements-4-7/camera1280.png .pod/screenshots/requirements-4-7/camera390.png .pod/screenshots/requirements-4-7/cancelBids1280.png .pod/screenshots/requirements-4-7/cancelBids390.png .pod/screenshots/requirements-4-7/cancelled1280.png .pod/screenshots/requirements-4-7/cancelled390.png .pod/screenshots/requirements-4-7/caughtUp1280.png .pod/screenshots/requirements-4-7/caughtUp390.png .pod/screenshots/requirements-4-7/clock1280.png .pod/screenshots/requirements-4-7/clock390.png .pod/screenshots/requirements-4-7/closed1280.png .pod/screenshots/requirements-4-7/closed390.png .pod/screenshots/requirements-4-7/correct1280.png .pod/screenshots/requirements-4-7/correct390.png .pod/screenshots/requirements-4-7/disconnect1280.png .pod/screenshots/requirements-4-7/disconnect390.png .pod/screenshots/requirements-4-7/early1280.png .pod/screenshots/requirements-4-7/early390.png .pod/screenshots/requirements-4-7/empty1280.png .pod/screenshots/requirements-4-7/empty390.png .pod/screenshots/requirements-4-7/ending_soon1280.png .pod/screenshots/requirements-4-7/ending_soon390.png .pod/screenshots/requirements-4-7/error1280.png .pod/screenshots/requirements-4-7/error390.png .pod/screenshots/requirements-4-7/failedLoad1280.png .pod/screenshots/requirements-4-7/failedLoad390.png .pod/screenshots/requirements-4-7/fashion1280.png .pod/screenshots/requirements-4-7/fashion390.png .pod/screenshots/requirements-4-7/fresh1280.png .pod/screenshots/requirements-4-7/fresh390.png .pod/screenshots/requirements-4-7/hasselblad1280.png .pod/screenshots/requirements-4-7/hasselblad390.png .pod/screenshots/requirements-4-7/included1280.png .pod/screenshots/requirements-4-7/included390.png .pod/screenshots/requirements-4-7/invalid1280.png .pod/screenshots/requirements-4-7/invalid390.png .pod/screenshots/requirements-4-7/invalidText1280.png .pod/screenshots/requirements-4-7/invalidText390.png .pod/screenshots/requirements-4-7/late1280.png .pod/screenshots/requirements-4-7/late390.png .pod/screenshots/requirements-4-7/lateBid1280.png .pod/screenshots/requirements-4-7/lateBid390.png .pod/screenshots/requirements-4-7/leading1280.png .pod/screenshots/requirements-4-7/leading390.png .pod/screenshots/requirements-4-7/loadFail1280.png .pod/screenshots/requirements-4-7/loadFail390.png .pod/screenshots/requirements-4-7/loading1280.png .pod/screenshots/requirements-4-7/loading390.png .pod/screenshots/requirements-4-7/lost1280.png .pod/screenshots/requirements-4-7/lost390.png .pod/screenshots/requirements-4-7/lot1280.png .pod/screenshots/requirements-4-7/lot390.png .pod/screenshots/requirements-4-7/myReload1280.png .pod/screenshots/requirements-4-7/myReload390.png .pod/screenshots/requirements-4-7/noBids1280.png .pod/screenshots/requirements-4-7/noBids390.png .pod/screenshots/requirements-4-7/noLive1280.png .pod/screenshots/requirements-4-7/noLive390.png .pod/screenshots/requirements-4-7/none1280.png .pod/screenshots/requirements-4-7/none390.png .pod/screenshots/requirements-4-7/notice1280.png .pod/screenshots/requirements-4-7/notice390.png .pod/screenshots/requirements-4-7/off1280.png .pod/screenshots/requirements-4-7/off390.png .pod/screenshots/requirements-4-7/offline1280.png .pod/screenshots/requirements-4-7/offline390.png .pod/screenshots/requirements-4-7/omitted1280.png .pod/screenshots/requirements-4-7/omitted390.png .pod/screenshots/requirements-4-7/otherReview1280.png .pod/screenshots/requirements-4-7/otherReview390.png .pod/screenshots/requirements-4-7/outbid1280.png .pod/screenshots/requirements-4-7/outbid390.png .pod/screenshots/requirements-4-7/page11280.png .pod/screenshots/requirements-4-7/page1390.png .pod/screenshots/requirements-4-7/page21280.png .pod/screenshots/requirements-4-7/page2390.png .pod/screenshots/requirements-4-7/paid1280.png .pod/screenshots/requirements-4-7/paid390.png .pod/screenshots/requirements-4-7/radio1280.png .pod/screenshots/requirements-4-7/radio390.png .pod/screenshots/requirements-4-7/raise1280.png .pod/screenshots/requirements-4-7/raise390.png .pod/screenshots/requirements-4-7/receipt1280.png .pod/screenshots/requirements-4-7/receipt390.png .pod/screenshots/requirements-4-7/reconnect1280.png .pod/screenshots/requirements-4-7/reconnect390.png .pod/screenshots/requirements-4-7/refused1280.png .pod/screenshots/requirements-4-7/refused390.png .pod/screenshots/requirements-4-7/retry1280.png .pod/screenshots/requirements-4-7/retry390.png .pod/screenshots/requirements-4-7/review1280.png .pod/screenshots/requirements-4-7/review390.png .pod/screenshots/requirements-4-7/rolex1280.png .pod/screenshots/requirements-4-7/rolex390.png .pod/screenshots/requirements-4-7/sameAccount1280.png .pod/screenshots/requirements-4-7/sameAccount390.png .pod/screenshots/requirements-4-7/scheduled1280.png .pod/screenshots/requirements-4-7/scheduled390.png .pod/screenshots/requirements-4-7/seller1280.png .pod/screenshots/requirements-4-7/seller390.png .pod/screenshots/requirements-4-7/settings1280.png .pod/screenshots/requirements-4-7/settings390.png .pod/screenshots/requirements-4-7/skeleton1280.png .pod/screenshots/requirements-4-7/skeleton390.png .pod/screenshots/requirements-4-7/sold1280.png .pod/screenshots/requirements-4-7/sold390.png .pod/screenshots/requirements-4-7/stale1280.png .pod/screenshots/requirements-4-7/stale390.png .pod/screenshots/requirements-4-7/staleReview1280.png .pod/screenshots/requirements-4-7/staleReview390.png .pod/screenshots/requirements-4-7/stillPay1280.png .pod/screenshots/requirements-4-7/stillPay390.png .pod/screenshots/requirements-4-7/suspended1280.png .pod/screenshots/requirements-4-7/suspended390.png .pod/screenshots/requirements-4-7/tie1280.png .pod/screenshots/requirements-4-7/tie390.png .pod/screenshots/requirements-4-7/two1280.png .pod/screenshots/requirements-4-7/two390.png .pod/screenshots/requirements-4-7/unconfirmed1280.png .pod/screenshots/requirements-4-7/unconfirmed390.png .pod/screenshots/requirements-4-7/unsold1280.png .pod/screenshots/requirements-4-7/unsold390.png .pod/screenshots/requirements-4-7/visitor1280.png .pod/screenshots/requirements-4-7/visitor390.png .pod/screenshots/requirements-4-7/visitorClosed1280.png .pod/screenshots/requirements-4-7/visitorClosed390.png .pod/screenshots/requirements-4-7/watchSold1280.png .pod/screenshots/requirements-4-7/watchSold390.png .pod/screenshots/requirements-4-7/watched1280.png .pod/screenshots/requirements-4-7/watched390.png .pod/screenshots/requirements-4-7/watchlist1280.png .pod/screenshots/requirements-4-7/watchlist390.png
---
Conflicts: none

## Scope and evidence

Worktree b18156a. README setup, sample-admin, sample-data and dev, ports 20070–20072, fresh pod_requirements_4_7 after preserving an older test database. Local stand-ins only. Chromium at 1280 and 390. Each image stem below has both widths as suffixes in the header directory. SQL fixture changes advanced deadlines, added 26 photo-backed lots for paging and arranged empty inventory. Times UTC. No application or test edits.

## Findings

### F1 · Bid review quotes the old price after another bidder raises it
Severity: high
Category: core-flow
Breaks: REQ-5 AC1 “Price, bid count, end time and the viewer's own status … update on every open page within 1 second” and REQ-3 AC10 “current bid”.
Chance: normal. Theo opens 1291 at $4,650, Priya bids $6,200, then Theo reviews $6,500 following JRN-3.
Proof: seen. Within 320 ms the lot showed 27 bids and $5,025. Even after more than a second, review showed “Current bid $4,650” and the field still said “Enter $4,675 or more.” Reload and repeat with the same amount gives $5,025 and $5,050 minimum. See otherReview, stale, correct. A second Priya session also offered $5,100 despite her $6,200 maximum until reload (staleReview, fresh).
Flow: broken. A bidder is asked to confirm against a superseded price. Reloading before review restored the current values.
Workaround: Reload the lot and enter the amount again. tried
Live with it: no (MISLED). The bidder sees an incorrect public price at the point of commitment.
When: now

### F2 · My bids misses a newly bid lot in another tab
Severity: medium
Category: core-flow
Breaks: REQ-7 AC5 “My bids lists every lot the user bid on” and REQ-5 AC1 “on every open page within 1 second”.
Chance: occasional. Priya leaves My bids open while placing her first bid on another lot in a second tab.
Proof: seen. Open My bids, confirm $3,500 on 1306. HTTP 201 bid 15 at $2,225. No Hasselblad row at 1.6 s or after another 1.8 s plus screenshots. Reload shows Leading with the correct amount. Repeated on 1291. Existing rows still changed to Outbid. See beforeNew, accepted, omitted, included.
Flow: broken. The open list silently omits a live commitment.
Workaround: Reload My bids. tried
Live with it: no (PRD). A bidder monitoring active bids misses the new one.
When: release

## Criteria

|REQ.AC|Promises|Verdict|Observed evidence|
|---|---|---|---|
|4.1|Final two minutes, repeat indefinitely, receipt new end|met|1308 bids 48–50 at 23:03:42.251, 23:04:08.967, 23:04:18.720. Three extended entries, each +120 s. receipt and tie show new ends. 1306 bid 15 at 59m left returned extended=false. No finite run proves infinity.|
|4.2|Server clock, only before end|met|Bid 50 extended before end. With worker paused and browser still showing 9h, 1305 returned 409 after DB end. Count stayed 22.|
|4.3|Exact ended and cancelled refusals without receipts|met|lateBid “This auction has ended.” and refused “This auction was cancelled.” after admin removal of 1309 during review. No new receipt, counts 22 and 13.|
|4.4|One close within 1s, restart and overdue catch-up|met|1308 closed 207 ms after end, one closed log entry, one order. 1305 closed at 23:07:28.429 on worker resume. Restart evidence below.|
|4.5|Highest maximum, first on tie, increment pricing|met|sold shows 49 and 50 both $132,000, earlier Bidder 1 won at cap. 1268 Bidder 1 won at $2,875 with $2,950 maximum. 1308 previously advanced to $129,500 against $129,000.|
|4.6|Sold replaces entry with price, numbered winner and Verify result. Unsold start, time, explanation, log, verification|met|sold, late and unsold show 1308 and 1249 ($45, “No bids, so there is no winner.”).|
|5.1|All pages update price, count, end and own standing in 1s|partly|F1 and F2. 1291 reached 27 bids in 319–320 ms on lot, Watchlist and browse. notice and outbid show standing. receipt, tie show extensions.|
|5.2|Reconnecting, last known, disable bid, catch up|met|Closed test browser socket while offline. reconnect shows Reconnecting, Last known bid/end and disabled Review bid. Bid from other browser, reconnect without reload gave 32 bids, $14,500, You're winning (caughtUp). Stale form covered by F1.|
|5.3|Same price and end across viewers|partly|1308 agreed at $132,000 and 1m 55s across visitor, bidder, receipt, watch and list. F1 shows disagreement in review.|
|5.4|Second ticks, red below 15m, server ±1s with clock skew, lighter contrasting banner|met|clock. Date.now +1h. 14m56s→14m55s #C42B10, 15m43s→15m42s #171719. 429.259s remaining displayed 7m09s. Banner #FF8A73 on dark.|
|5.5|Named outbid notice opens lot|met|outbid, notice. “You've been outbid on the 1989 Porsche 911 Turbo.” View lot opened /lots/1308.|
|6.1|Title, description, category, number, location scoped by view|met|GET /api/lots search hasselblad→1306, chrome→1268, cameras→1268/1306, 1308→1308, Portland→1304, 1254→[] live and [1254] closed.|
|6.2|Combined category, price range, Live, ≤1h, Scheduled and Closed, shared controls, validation|met|hasselblad, scheduled, closed, ending_soon, visitorClosed, invalid and badInput. 59m50s included, >60m excluded. x and 2601 over 2600 both “Enter a lowest price below the highest.”|
|6.3|Default ending, newest, bids, ascending and descending prices|met|Sample API first three respectively 1304/1291/1308, 1310/1309/1302, 1308/1304/1291, 1309/1310/1302, 1308/1304/1305. browse menu.|
|6.4|24, next, previous|met|page1 and page2. QA search, 24 links then 25–26, Previous restored /?q=QA.|
|6.5|No matches, Clear filters and no live inventory|met|fashion shows “No auctions match. Try fewer words or another category.” and Clear filters. Empty inventory below.|
|6.6|Photo, heart, countdown, title, public price, count, scheduled start and closed status|met|browse, scheduled (1312 Dec 31 6:02 PM EST), closed (Sold, Unsold, Cancelled).|
|6.7|Three live slides, arrows, title, bid, time, CTA, heart, responsive REQ-27 layout, hidden outside default|met|browse, rolex, watched, visitor. Next Porsche→Rolex→Eames, Previous→Rolex. View auction opened 1308. Absent on page1, hasselblad and closed.|
|6.8|Cameras up to $2,600|met|hasselblad shows only Hasselblad 500C/M $2,150.|
|6.9|Placeholder cards, failure words and retry|met|skeleton during suspended API. failedLoad “We couldn't load auctions. Try again.” Try again returned both watches (retry).|
|7.1|Watch/unwatch, consistent hearts, no navigation, persistence and visitor prompt|met|visitor “Sign in to watch”. watched, lot and watchlist. Both 1308 buttons reported Stop watching after reload. watchSold then removing it gave empty copy. Watched 1291 and 1306 on lot.|
|7.2|Outbid, ending for watchers and bidders, won/lost, sold/unsold, paid both, unpaid seller, removal seller and all bidders|met|bin/sent-mail showed outbid on Porsche, ending on Rolex and Hasselblad (Priya before bid 15), won/sold and three losses on Technics, unsold lamp, “Payment received for Technics SL-1200 MK2” and “Priya Raman paid for Technics SL-1200 MK2” after stand-in payment, “1989 Porsche 911 Turbo wasn’t paid for” after DB deadline, one removal and three Braun cancellations.|
|7.3|Once per event and person even on retry|met|Zero repeated kind/user/subject groups. Retry evidence below.|
|7.4|Six optional switches, mandatory won/sold/removed, invite, confirmation, reset|met|settings and off. All six unchecked and saved. Priya lost and ending notifications skipped. Mandatory types absent from switches. Invite, confirm_email, password_reset all sent via local service.|
|7.5|Every bid, Leading, Outbid, Won, Lost, Cancelled, maximum and price, order link|partly|F2. leading, outbid, cancelBids, lost, included. Cancelled shows maximum only. Pay opened /orders/1 for $780.|
|7.6|Both empty messages and links to live|met|empty “Nothing saved yet. Select the heart on a lot to watch it.” noBids “You haven't bid yet.” Both offer See live auctions.|

### F3 · Paid order still offers Pay
Severity: medium
Category: prd
Breaks: REQ-7 AC5 order navigation. The link works but tells a buyer who has already paid to pay again.
Chance: normal. Priya pays for Technics and returns to My bids or lot 1254.
Proof: seen. included and stillPay show “Pay” and “Pay $780” even after fresh navigation. Following Pay opens paid, “You paid $780 on Dec 30, 6:05 PM EST.” No second charge observed.
Flow: works. The link reaches the correct order showing Paid.
Live with it: no (MISLED). The buyer sees a payment request for a settled order.
When: release
Already filed: BUG-171

## Permissions and limits

Y permits own data only, N prohibits, P public, S system only. Owner means the affected account, not automatically the seller. Admin column concerns other people's records unless indicated. Every account can use its own preferences and lists. A seller can bid on someone else's lot when otherwise eligible.

|Action and object|Signed out|Other account|Owner|Admin|Seller of lot|Suspended|Unconfirmed|Result and evidence|
|---|---|---|---|---|---|---|---|---|
|Search, view results, prices, counts and public close|P|P|P|P|P|P|P|met, browse, sold, admin, seller, suspended, unconfirmed|
|Place own bid on live lot, possibly extend|N|Y as self|Y bidder|N|N|N|N|partly, visitor, receipt, admin, seller, suspended, unconfirmed. REQ-11 AC2 governs despite inconsistent assumption at PRD line 931.|
|Bid once ended or cancelled|N|N|N|N|N|N|N|partly, 409 lateBid and refused from eligible bidder, closed UI has no form|
|Set end by extension, close, assign winner and order directly|S|S|S|S|S|S|S|met for automatic behavior only, timed DB and order observations above. No separate user action specified.|
|Read bidder's private standing and live maximum|N|N|Y|N|N|own|own|partly, leading, lot, visitor, seller. Public history sealed while live|
|Receive or open bidder's personal outbid notice|N|N|Y|N|N|own|own|partly, notice and outbid, other viewers saw public updates|
|Save watch on own list|N|N for others|Y|own|own|own|own|partly, visitor and watched|
|Remove watch from own list|N|N|Y|own|own|own|own|partly, watchSold then empty|
|Read Watchlist|N|N|Y|own|own|own|own|partly, signed out /watchlist → /sign-in, empty admin vs Priya watchlist|
|Read My bids and own maximums|N|N|Y|own|own|own|own|partly, signed out /my-bids → /sign-in, noBids vs included|
|Open winner's order after close|N|N|Y|N|Y as seller|own|own|partly, Pay reached /orders/1. No unrelated order access checked|
|Read email choices|N|N|Y|own|own|own|own|partly, settings|
|Save optional email choices|N|N|Y|own|own|own|own|partly, off and skipped rows|
|Disable mandatory email|N|N|N|N|N|N|N|partly, absent controls, actual delivery|
|Dispatch auction, payment and removal emails|S|S|S|S|S|S|S|met for observed delivery. Admin removal triggered seller and bidder mail. Event recipients in 7.2|
|Request reset, issue invitation, trigger confirmation|reset|reset|reset/confirm|invite/reset|own|own|own|partly, local invite, sign-up, reset and confirm_email rows. Sending handled by worker|
|Replay private requests under unauthorized identities for the N cells above|N|N|N where marked|N where marked|N where marked|N where marked|N where marked|not checked. Cross-account request replay and attempted unauthorized writes were outside permitted testing. Founder should obtain an independent authorized access-control QA result covering these denials and side effects before sign-off.|

## Follow-up evidence and notes

- F1 overlaps the stale price in BUG-143. Already filed: BUG-143. This run also reproduced it for a viewer who had never led and simply opened review after another bid. The ordinary bid flow, without any exceptional timing or second tab for Theo, warrants high rather than the prior medium.
- STR-27 follow-up: raise shows leader bid 29 resetting 1291 to 120 seconds. early shows bid 33 with 129.97273 seconds left unchanged. Exact equality at 120.000 seconds was not forced. STR-32 restart: 1306 closed 107 ms after deadline before shutdown. 1303 expired while stopped and closed on restart at 23:11:14.783 UTC, 2.177 s after its deadline including downtime. Query of auctions 3, 5, 6 and 8 returned one closed log entry and one order each after restart.
- noLive shows “No live auctions right now.” on the unfiltered page after moving remaining live fixtures to Scheduled. two shows the two-slide banner. The cancelled row in My bids shows only the maximum, as drawn in the trusted mockup. The closed catalog still showed $315 for the cancelled radio.
- STR-4 follow-up: suspended local mail stand-in during password resets. Job 329 recorded sent, 330 remained claimed after an ambiguous timeout. Each appeared once in bin/sent-mail. Requeued both jobs twice each in the test queue. Six executions succeeded total, reset count stayed three including Theo's earlier reset. This checks duplicate execution and uncertain delivery, not a simulated explicit Postmark refusal.
- STR-39 and STR-63 distinguish updating existing rows from new membership. F2 is limited to a missing new row on an already open page. Fresh navigation returned all six lots including only one entry for repeated bids on 1308.
- Browser, app launcher and local child processes ended. Existing shared Docker PostgreSQL remained up. Prior database restored to its original name, QA database preserved as pod_requirements_4_7_run230155.
