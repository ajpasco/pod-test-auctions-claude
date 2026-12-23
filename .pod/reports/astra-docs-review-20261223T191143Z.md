## Verdict

On `main` at `f31c9c7`, Claude used pod-works to build the auction flow through order viewing. Checkout and independent verification remain unfinished, so the full journey in `idea/prd.md:7–11` is incomplete. The worked examples match, but the desktop design differs and “Result verified” can overstate what the browser checked.

## Findings

**Delivery.** Claude’s latest reports (`.pod/reports/STR-*`) show completed builds and passing review and QA for 42 of 58 stories (0–34, 38–43, 46). The saved demo (`.pod/demo/whole-app/acs.md:3–11,515`) counts 179 demonstrations, 26 indirect checks and one miss, with repeated criteria. My listings shows “0 bids” before bidding opens (known: BUG-179). Of 180 bug files, 20 say fixed. Sample email noise appears twice (known: BUG-132 and BUG-180).

**Matches.** The demo covers accounts, listing, search, watching, bidding, live updates, closing, orders, profiles and browser verification. It records the $2,600 Hasselblad filter, Porsche bid 48 at $129,500 and nine-bid Technics sale at $780 (lines 351, 67, 185). The Next.js/FastAPI/PostgreSQL stack, row lock, database clock and extensions match (`idea/tech-spec.md:7,169–175`, `docs/spec.md:289–295`, `api/app/auctions/bidding.py:65–146`).

**Planned separately.** STR-35–37 cover standalone verification, receipt lookup and outside publication. STR-44–45 cover checkout and expiry (`web/components/order/order.tsx:80`). STR-47–51 cover rating, moderation and deletion. STR-52–57 cover backup automation and published proofs. Missing features in these stories are expected.

**Evidence.** Static review using saved screenshots including the December 19 capture of [Lotline v1](https://lotline-live-auctions-jp.afootladle1.chatgpt.site). Sign-in blocked interactive comparison. No app, test or database runs. Paths relative to `api/app/` or `web/components/`. Screens in `docs/mockup.html`.

### A1 · Retry can discard an edited maximum
Severity: critical

Category: data

Where: REQ-3 AC10–13, `bid-form/bid-form.tsx:59–88,196`, `auctions/bidding.py:79–90`

If $131,000 lands but its response is lost, confirming $140,000 reuses the token and returns “Bid accepted” for $131,000. `web/e2e/bid-refused.spec.ts:186–204` retries unchanged. The old issue was replacing the token (known: BUG-106). **Smallest fix** Resolve the first receipt before confirming a different amount.

### A2 · Invalid auctions can pass
Severity: critical

Category: data

Where: Both PRDs REQ-3/4/10, `web/lib/verify/checks.ts:182–215`, `log/checks.py:194–228`

Both verifiers check the final standings and any recorded extensions. They skip individual minimums, mandatory extensions and early closing. A bid ten seconds before the end can pass without its two extra minutes. **Smallest fix** Replay the existing minimum, limit and extension rules in order. Check closing time against the resulting end.

### A3 · Verification can describe another lot
Severity: critical

Category: data

Where: `verify-result/verify-result.tsx:41–58,93–98,116,166`, `save-log/save-log.tsx:23`, `bid-log/bid-log.tsx:60–65`

The dialog uses the selected lot’s title without comparing lot numbers or outcomes. Another lot’s valid response could pass. View and Save fetch again. **Smallest fix** Match lot, status, winner and price first. Display and save the checked file.

### A4 · An export can straddle closing
Severity: critical

Category: data

Where: `idea/mockup-spec.md:50`, `log/public_log.py:73–100`, `auctions/closing.py:55–65`

Closing between the status and entry reads can produce a “live” file with revealed maximums and no result. This affects whole downloads beyond paginated counts (known: BUG-97). **Smallest fix** Read status, result and entries in one snapshot.

### A5 · Admin bidding remains possible
Severity: critical

Category: security

Where: Both PRDs REQ-11 AC2, `docs/spec.md:354`, FastAPI rule 5, `routers/bids.py:18–45`, `bid-panel/bid-panel.tsx:54–73`

Both PRDs forbid admins creating bids. Only admin modules are restricted. Ordinary bidding admits confirmed, unsuspended admins on others’ lots. **Smallest fix** Apply the existing admin flag to bid eligibility and hide the form.

### A6 · Deletion plan leaves indirect links
Severity: critical

Category: security

Where: `idea/prd.md:243`, `docs/spec.md:310,315–316,345`, STR-51, `auctions/bidding.py:150–161`, `auctions/closing.py:61–78`

STR-51 checks erased names and `auction_bidders`. Neither covers outbid notices pairing account and bid IDs, or orders pairing buyers with winning lots. **Smallest fix** Include both indirect account links in STR-51’s unlinking requirement.

### A7 · Late payment has two outcomes
Severity: critical

Category: data

Where: Both PRDs REQ-8, `docs/prd.md:646`, `docs/spec.md:339,429–430`, `stories/STR-45.md:7–10,19–21`

STR-45 closes checkout at 48 hours. The spec accepts late payments until the sweep, potentially longer during downtime. The PRD protects timely payments reported late. **Smallest fix** Make the completion time decisive in both documents before STR-44.

### A8 · A short lead can disappear
Severity: high

Category: core-flow

Where: REQ-5 AC5, `live/hub.py:125–144`, `live-provider/live-provider.tsx:139–150`, `bid-form/bid-form.tsx:86–89`

Winning then losing within 200 ms can yield just one update, “outbid”. The notice requires a previous live “leading” update. A winning receipt alone never triggers it. **Smallest fix** Reconcile receipt standing with the latest update before deciding on the notice.

### A9 · Last-second watches miss mail
Severity: high

Category: prd

Where: `docs/prd.md:224–226`, `listings/watches.py:23–33`, `notify/due.py:25–80`, `tasks.py:163–170`

A first watch after the final sweep before closing creates no email. The existing report identifies only missing coverage (known: BUG-140). **Smallest fix** Queue the existing deduplicated notification when watching within the hour.

### A10 · Email delivery can be missed
Severity: high

Category: prd

Where: Both PRDs REQ-7 AC3, `idea/tech-spec.md:213`, `docs/spec.md:337`, `notify/sending.py:45–65`, `notify/due.py:85–105`

A crash between claiming and sending can leave even winners without mail. Stuck claims trigger alerts only. **Smallest fix** Qualify the guarantee and reconcile uncertain sends using the alert.

### A11 · First deployment instructions fail
Severity: high

Category: deploy

Where: `docs/deploy.md:74–87`

After `cd api`, `cd web` fails. The same error affects README tests (known: BUG-7). **Smallest fix** Run each directory change in a subshell.

### A12 · Rolling release protection dropped
Severity: medium

Category: deploy

Where: `idea/tech-spec.md:226`, `docs/spec.md:351,356`, `docs/deploy.md:94–116`

Schema compatibility remains. The one-release endpoint guarantee disappeared, risking mixed versions during rollout. **Smallest fix** Restore the endpoint requirement in the existing release guidance.

### A13 · Pre-release backup scope shrank
Severity: medium

Category: deploy

Where: `idea/tech-spec.md:223,333–334`, `docs/spec.md:353`, `release:61–72`, `release.config:2`

The original promises every release but configures migrations. Only `api/alembic/` changes trigger a fresh recovery point. **Smallest fix** State the migration-only policy explicitly in the departure list.

### A14 · Log format differs from the original
Severity: medium

Category: prd

Where: `idea/tech-spec.md:212`, `docs/spec.md:340`, `log/fingerprints.py:55–60`

The original prefixes the previous fingerprint to canonical JSON. The API places it inside JSON. Independently implemented verifiers would disagree. **Smallest fix** Document the working convention as a departure before STR-35.

### A15 · Some prices stay stale
Severity: medium

Category: core-flow

Where: Both PRDs REQ-5, `profile/profile.tsx:68–87`, `accounts/profiles.py:112–132`, `web/lib/live.ts:48–51`, `listings/watches.py:44–49`, `docs/spec.md:334`

Profiles never subscribe. Watchlists return every lot but subscriptions truncate at 100. Workaround: Open the lot directly. **Smallest fix** Reuse live cards and keep displayed batches within the existing limit.

### A16 · Bid guidance contradicts the rules
Severity: medium

Category: prd

Where: `idea/mockup-spec.md:27,33`, `#b-accepted-out`, `#b-raise`, `bid-receipt/bid-receipt.tsx:41`, `bid-review/bid-review.tsx:66`, `bid-form/bid-form.tsx:68–70`, `web/e2e/bid.spec.ts:130–154`

The $129,000 tie says “higher”. The raise warning claims a price constraint even when $105 versus $100 leaves the price unchanged (`docs/prd.md:606`). A $131,000 leader sees a $131,500 minimum when $131,000.01 works (`auctions/price.py:40–51`). **Smallest fix** Say “ahead” and “may rise”. Show `minimum_cents` and correct the expectations.

### A17 · Old decisions persist on screens
Severity: medium

Category: prd

Where: `docs/prd.md:160,188–196,469–478,616`, `#a-rating`, `#m-paid-seller`, `#b-unpaid`, `order/order.tsx:61–62`, STR-44/45/50

The mockup still names comment writers and invites sellers to rate buyers. Unpaid copy implies admins see the order, though `payments/orders.py:41–55` denies access. **Smallest fix** Remove names and the seller invitation. Specify that admins see only the count.

### A18 · Proof criteria conflict
Severity: medium

Category: test

Where: `idea/prd.md:147,271–272`, `docs/prd.md:554–560`, STR-53–55, `routers/lots.py:12–29`

Refusing every cross-account listing read would break public browsing. Accepted late bids move the “final” minute. Fast refusals could satisfy throughput without meaningful bidding. **Smallest fix** Limit refusals to private reads and unauthorized writes. Measure against scheduled end and distinguish accepted bids from requests.

### A19 · Review omits technical requirements
Severity: medium

Category: test

Where: `run-role:913–924,1365`, `roles/review.md:8`, `roles/batch-review.md:8`, `roles/qa.md:7–18`

Trusted inputs omit `docs/spec.md`. Passing reviews cannot establish systematic coverage. Individual reviewers may have opened it independently. **Smallest fix** Include the relevant spec alongside current inputs. Avoid a recurring separate audit.

### A20 · Different desktop composition
Severity: medium

Category: visual

Where: `idea/mockup-spec.md:13–19`, original Site v1, `#b-browse`, `.pod/screenshots/STR-38/{mockup-b-browse,after-banner-card}-desktop.png`, `featured-banner/featured-banner.module.css:8–22`, `docs/prd.md:13–28`

The original 1200px capture shows a panoramic photo, icon categories and compact filters. The 1280px mockup and build put copy beside a half-width illustration instead of over the photo. Expanded filters push cards lower. The 4/3/2 grid matches (`catalog/catalog.module.css:1–17`). **Smallest fix** Extend the existing image under the dark gradient. Treat sample art as illustrative.

### A21 · Sample sequence changed meaning
Severity: low

Category: prd

Where: `idea/lotline-1268.json:1–16`, `docs/spec.md:340,417`, `seed/bids.py:22`, `log/fingerprints.py:63–65`, `auctions/bidding.py:112–129`, `log/entries.py:67–75`

Leica matches 19 bids at $2,875. Sample `seq` counts bids. Export `seq` includes opening and extension events, so using it gives wrong receipt numbers. **Smallest fix** Document `data.bid` as the sample sequence equivalent and production amounts as cents.

### A22 · The banner does unnecessary work
Severity: low

Category: prd

Where: `listings/featured.py:21–25`, `listings/browse.py:17,104–140`

The banner counts all matches and loads up to 24 cards to display three. **Smallest fix** Use the same card query with limit three and skip pagination.

## Removed

Excluded Render, agreed changes, demo controls and duplicate issues from the gap list.

## Deferred

Interactive comparison needs signed-in Site access. Allow roughly 30 minutes for remaining bidder screens.

## Questions for Allan

- Keep the 48-hour cutoff and accept delayed reports of timely payments. Should STR-45 govern?
- Keep the approved controls. Should visual work go beyond the written brief?
- Include the spec in existing reviews. Approve that change to the kit?
