role: final-qa
story: requirements-24-27
provider: codex
model: gpt-6.3-astra
effort: medium
sandbox: full
started: 2026-12-31T00:08:07Z
finished: 2026-12-31T00:16:40Z
exit: 0
commit: b18156a4ea2265e4916883811200bf1c4c688e0a
tokens: input=4065318 cached=3988371 cache_write=0 output=15603
turns: 1
cost_usd: 2.84
verdict: pass
commits:
tests: passed=24 failed=0 command="Chromium Playwright and local API checks by PRD criterion"
screenshots: .pod/screenshots/requirements-24-27/banner-1200.png .pod/screenshots/requirements-24-27/banner-1280.png .pod/screenshots/requirements-24-27/banner-390.png .pod/screenshots/requirements-24-27/banner-670.png .pod/screenshots/requirements-24-27/banner-671.png .pod/screenshots/requirements-24-27/cancelled-1280.png .pod/screenshots/requirements-24-27/cancelled-390.png .pod/screenshots/requirements-24-27/closed1-1280.png .pod/screenshots/requirements-24-27/closed1-390.png .pod/screenshots/requirements-24-27/closed2-1280.png .pod/screenshots/requirements-24-27/closed2-390.png .pod/screenshots/requirements-24-27/dark-1280.png .pod/screenshots/requirements-24-27/dark-390.png .pod/screenshots/requirements-24-27/earlier-1280.png .pod/screenshots/requirements-24-27/earlier-390.png .pod/screenshots/requirements-24-27/empty-1280.png .pod/screenshots/requirements-24-27/empty-390.png .pod/screenshots/requirements-24-27/featured1-1280.png .pod/screenshots/requirements-24-27/featured1-390.png .pod/screenshots/requirements-24-27/featured2-1280.png .pod/screenshots/requirements-24-27/featured2-390.png .pod/screenshots/requirements-24-27/leading-1280.png .pod/screenshots/requirements-24-27/leading-390.png .pod/screenshots/requirements-24-27/live-1280.png .pod/screenshots/requirements-24-27/live-390.png .pod/screenshots/requirements-24-27/load-error-1280.png .pod/screenshots/requirements-24-27/load-error-390.png .pod/screenshots/requirements-24-27/log-1280.png .pod/screenshots/requirements-24-27/log-390.png .pod/screenshots/requirements-24-27/long-1200.png .pod/screenshots/requirements-24-27/long-1280.png .pod/screenshots/requirements-24-27/long-390.png .pod/screenshots/requirements-24-27/long-670.png .pod/screenshots/requirements-24-27/long-671.png .pod/screenshots/requirements-24-27/my-bids-1280.png .pod/screenshots/requirements-24-27/my-bids-390.png .pod/screenshots/requirements-24-27/my-listings-1280.png .pod/screenshots/requirements-24-27/my-listings-390.png .pod/screenshots/requirements-24-27/outbid-1280.png .pod/screenshots/requirements-24-27/outbid-390.png .pod/screenshots/requirements-24-27/page-two-1280.png .pod/screenshots/requirements-24-27/page-two-390.png .pod/screenshots/requirements-24-27/phone-ines.okafor-bottom-390.png .pod/screenshots/requirements-24-27/phone-ines.okafor-top-390.png .pod/screenshots/requirements-24-27/phone-priya-bottom-390.png .pod/screenshots/requirements-24-27/phone-priya-top-390.png .pod/screenshots/requirements-24-27/phone-visitor-bottom-390.png .pod/screenshots/requirements-24-27/phone-visitor-top-390.png .pod/screenshots/requirements-24-27/receipt-1280.png .pod/screenshots/requirements-24-27/receipt-390.png .pod/screenshots/requirements-24-27/result-1280.png .pod/screenshots/requirements-24-27/result-390.png .pod/screenshots/requirements-24-27/return-1280.png .pod/screenshots/requirements-24-27/return-390.png .pod/screenshots/requirements-24-27/reveal-1280.png .pod/screenshots/requirements-24-27/reveal-390.png .pod/screenshots/requirements-24-27/review-1280.png .pod/screenshots/requirements-24-27/review-390.png .pod/screenshots/requirements-24-27/role-admin-1280.png .pod/screenshots/requirements-24-27/role-admin-390.png .pod/screenshots/requirements-24-27/role-garage-1280.png .pod/screenshots/requirements-24-27/role-garage-390.png .pod/screenshots/requirements-24-27/role-ines.okafor-1280.png .pod/screenshots/requirements-24-27/role-ines.okafor-390.png .pod/screenshots/requirements-24-27/role-maximiliana.f-1280.png .pod/screenshots/requirements-24-27/role-maximiliana.f-390.png .pod/screenshots/requirements-24-27/role-theo-1280.png .pod/screenshots/requirements-24-27/role-theo-390.png .pod/screenshots/requirements-24-27/role-visitor-1280.png .pod/screenshots/requirements-24-27/role-visitor-390.png .pod/screenshots/requirements-24-27/scheduled-1280.png .pod/screenshots/requirements-24-27/scheduled-390.png .pod/screenshots/requirements-24-27/signin-1280.png .pod/screenshots/requirements-24-27/signin-390.png .pod/screenshots/requirements-24-27/six-1280.png .pod/screenshots/requirements-24-27/six-390.png .pod/screenshots/requirements-24-27/sold-1280.png .pod/screenshots/requirements-24-27/sold-390.png .pod/screenshots/requirements-24-27/thresholds-1280.png .pod/screenshots/requirements-24-27/thresholds-390.png .pod/screenshots/requirements-24-27/unsold-1280.png .pod/screenshots/requirements-24-27/unsold-390.png .pod/screenshots/requirements-24-27/unsold-check-1280.png .pod/screenshots/requirements-24-27/unsold-check-390.png .pod/screenshots/requirements-24-27/watched-1280.png .pod/screenshots/requirements-24-27/watched-390.png .pod/screenshots/requirements-24-27/watchlist-1280.png .pod/screenshots/requirements-24-27/watchlist-390.png .pod/screenshots/requirements-24-27/won-1280.png .pod/screenshots/requirements-24-27/won-390.png
---
Conflicts: none

## Scope and method

Fresh local PostgreSQL database pod_requirements_24_27, ports 20270–20272, README bin/setup, bin/sample-admin, bin/sample-data and bin/dev. Chromium via project Playwright at 390×844 and 1280×750 plus breakpoint checks. Screenshot names below refer to both width suffixes unless specified. I used the trusted PRD and inline mockup. The snapshot had no separate design or features directories. Local sample sessions and stand-ins only. I adjusted test times, account flags and a title, added 24 photo listings for the worker to close and simulated a failed watch request. No application or test edits.

## Criteria

|Criterion|Verdict|Observed proof|
|---|---|---|
|24 AC1|met|live, sold. Right column after time and before $500 increment and form. Only bids 47–44, newest first. Bid 47 · Bidder 1, Sealed, 47-a0a341a819a5, Dec 30, 4:43 PM EST. Sold bid 9 shows $790 maximum.|
|24 AC2|met|earlier, log. Show earlier bids added 43–40. View bid log → Save log downloaded lotline-1308.json with 48 entries including opening. Final bid data keys bid, seal, time, bidder.|
|24 AC3|met|leading, outbid, reveal. 323 ms from Confirm bid to Bid 49 visible in second visitor browser. Bid 50 became first and changed from Sealed to $134,000 maximum on worker close without reload. Database sold, 50 bids, 13250000 cents.|
|24 AC4|met|live and earlier. Both widths kept countdown, history, increment, input order, stacked on phone.|
|24 AC5|met|scheduled and empty on 1312 both read “No bids yet.” Unsold 1249 read “No bids.” See unsold.|
|24 AC6|met|earlier. Internal scroller moved to 50px. Client/content 675/1154 at 750 high and 760/1446 at 844 high (90% rounded).|
|24 AC7|met|scheduled, live, leading after View lot, outbid after Theo bid, sold, won and unsold all retained history. cancelled showed Cancelled · Seller over Opened · Seller instead.|
|25 AC1|met|closed1 and closed2. Receipt code → Your receipts → Or check a closed auction. 24 loaded 400px source photos on page one, then two older results. Titles, lot numbers, close dates/times and $780 or Unsold. Newest pair 6023/6024 shared the same database close time, oldest 1249 last.|
|25 AC2|met|result. Next then selecting Technics stayed at /verify?page=2. Result verified with five Pass lines covering order, seals, outcome, deadline and seller.|
|25 AC3|met|result. “All 9 maximums match their seals”, Bidder 4, $790 winning, $770 runner-up, $10 increment, $780 final.|
|25 AC4|met|cancelled, closed1, closed2. Theo cancelled 1312 via My listings. Its close was newest yet neither page included it. All 26 sold/unsold lots accounted for.|
|26 AC1|met|empty, thresholds. 2d 4h. Across day/hour/minute boundaries 1d 0h → 23h 59m 58s, 01h 00m 04s → 59m 58s and 1m 04s → 58s.|
|26 AC2|met|One-second samples at 390, seconds before → after. Card 04→03, banner 33→32, lot 38→37, review 36→35, receipt 34→33, Watchlist 38→37, My bids 58→57, My listings 52→51. See thresholds, banner, live, review, receipt, watchlist, my-bids, my-listings.|
|26 AC3|met|All eight used tabular-nums and nowrap. Unchanged x and single-line widths in the same order at 390 were 49.75, 139.78, 152.48, 85.09, 87.67, 87.67, 85.09 and 24.09px respectively.|
|27 AC1|met|banner-671 and banner-1280. Cover image matched 599×320 and 1142×371 banner boxes. Left gradient under title, current bid, Ends in, View auction and heart. Car visible on right. View auction opened 1308.|
|27 AC2|met|banner. Small FEATURED AUCTION above title, preceding dot rgb(244,66,35).|
|27 AC3|met|banner-1200. 22px figures, 14px labels, 1px translucent white divider.|
|27 AC4|met|banner-1200. Dots 22/6/6px centred at x600, 39px bottom gap. Accessibility tree “1 of 3” → “2 of 3” → “1 of 3” via Next and Previous.|
|27 AC5|met|banner, watched. Round white outline on photo, pressed heart filled rgb(255,138,115) after reload. Unwatch cleared database row.|
|27 AC6|met|banner-1200. Height 358px, first card top y624 in 750px viewport.|
|27 AC7|met|banner-670 and banner-390. Photos 638×479 and 358×269 above dark copy, label retained, dots centred at x335 and x195.|
|27 AC8|met|banner. Lower right 44px circles, black at 35%, 1px inset white at 60%, white arrows. Next inset 20px from right and bottom.|
|27 AC9|met|long at 390, 670, 671, 1200, 1280. 80 consecutive W characters wrapped. At 1200 height grew to 873px. “That didn't go through. Try again.” remained inside with 36px desktop and 84px phone below. No horizontal overflow.|
|27 AC10|met|featured2 and featured1. Closing other live lots left two dots and both arrows, then zero dots and no arrows.|

## Permissions

Owner means the account whose data or action is being tested. Other accounts include bidders and sellers. “Own” permits only that session's data. Public history, result checks and receipt codes are readable by all. The PRD explicitly prohibits admin bidding in REQ-11 AC2, which I applied over the conflicting rationale for showing the bell.

|Action or data|Signed out|Other account|Owner|Admin|Lot seller|Suspended / unconfirmed|Proof|
|---|---|---|---|---|---|---|---|
|Watch live 1308|No|Own|Yes|Own|Own|Own|PUT /api/auctions/3/watch 401 visitor, 204 Theo and admin. Priya's heart persisted. signin shows prompt.|
|Unwatch 1308|No|Own|Yes|Own|Own|Own|DELETE same path 401 visitor, 204 Theo and admin. Only Priya’s original user 2 row remained until her click removed it.|
|Read watch state and Watchlist|No private state|Own|Yes|Own|Own|Own|/api/watches 401 then 200 scoped. Only Priya returned 1308 after others removed theirs.|
|Read My bids|No|Own|Yes|Own|Own|Own|/api/my-bids 401 then 200. Only Priya’s response contained 13200000.|
|Read My listings|No|Own|Yes|Own|Own|Own|/api/my-listings 401 then 200. Only garage returned 1308.|
|Read saved receipts|No|Own|Yes|Own|Own|Own|/api/receipts 401 then 200. Only Priya’s collection contained 49-a8a553ed45fc. See closed1.|
|Read private live maximum and standing in lot, review or receipt|No|Own|Yes|Own|No bidder access to others|Own|/api/lots/1308 viewer null for visitor, null maximum for seller and admin, Theo 13400000, Priya 13200000, suspended bidder 12800000. All seven /api/auctions/3/log/file responses included public code but no salt or Priya maximum. See review and receipt.|
|Confirm bid on someone else's live lot|No|Own eligible only|Yes if eligible|No|No on own|No / No|POST /api/auctions/3/bids with maximum_cents 14000000 and fresh client_token returned 401 not_signed_in or 403 admin_cannot_bid, own_listing, account_suspended, email_not_confirmed. Count stayed 50. Priya and Theo succeeded earlier.|
 
I repeated session-scoped requests with visitor, garage, admin, Theo, Priya, suspended Maximiliana and unconfirmed Ines sessions. See role-* for the corresponding screens and outbid for Priya. The accepted $132,000 bid produced receipt 49 and the local outbid mail after Theo's $134,000 bid read “1989 Porsche 911 Turbo is now at $132,500. Your maximum was $132,000.” No refused request added a bid or changed the leader.

## Findings

One low-severity story discrepancy surfaced during follow-up. No now findings.

## Additional story checks

A second fresh seed let me repeat checks with new live lots. STR-60 with Date.now one hour ahead still showed the server intervals. At 390 the card held 87.671875px across 10h 00m 00s → 09h 59m 59s. Observed 1d 0h → 23h 59m 59s, 01h 00m 00s → 59m 59s, 1m 00s → 59s, 12m 30s and 45s.

STR-65 on 1312 showed bids 6–3 then 2–1 and removed the earlier button (six). The seventh bid added an extended event in the database but the history showed only 7–4. GET /api/auctions/13/log?only=bids omitted maximum and salt. At 390×700 Review bid, Sign in and Send again all scrolled into view at y530.77, height 44 (phone-*-top and bottom).

STR-72 visitor selection of 1249 returned “No bids, so there is no winner or price.” and two passes (unsold-check). Additional equal-time test lots kept the same order on reload. With 30 results, 24 then 6 (page-two). The mixed sold/unsold query returned both with closed_at. Without show=closed, status=sold and sort=recently_closed separately returned invalid_fields.

STR-66/77/79. 1200 loaded 1600.webp. Watching set banner, card and lot pressed. Next moved the 22px dot to position two. Dark mode used #ff8a73 for the urgent timer and #171719 on #f44223 for View auction. All four controls had 3px white keyboard outlines in light and dark at both widths. With a local forwarder delaying /api/featured by 2.5s, the styled Live auctions heading held y499.109375 before and after the two-line title arrived at 961, 965, 975 and 980. For the failure case the forwarder returned 503 only for that route.

## Finding 1 — No message when featured auctions fail to load

Severity: low
Category: prd
Breaks: STR-66 matrix “The banner fails to load” expects “Its message shows whole”.
Chance: occasional. A visitor opens the catalog while only the featured request fails.
Proof: seen. Return 503 on GET /api/featured and load /. Output began “Lotline / Sign in / Live auctions / Filters” with no error, while cards loaded. See load-error-390.png and load-error-1280.png. With the same endpoint delayed then successful the banner appeared. The separate failed watch action did display its complete message.
Flow: works. Users still see and can open lots from the catalog.
Live with it: yes. The missing message leaves users without an explanation. REQ-27 AC9 requires an unclipped message, and the existing watch error meets that wording. The explicit initial-load expectation is in the story matrix.
When: later


## Notes

The assigned database contained a previous run. I preserved it by renaming, used two fresh seeds in its place, then restored its original name and removed both temporary databases. The already-running shared PostgreSQL container stayed up. All QA launchers and child processes exited. Automatic review rejected forced removal of a temporary resized screenshot preview outside the project. It remains in the system temporary directory.
