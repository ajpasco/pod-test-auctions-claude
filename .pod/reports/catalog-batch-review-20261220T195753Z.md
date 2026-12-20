role: batch-review
story: catalog
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-20T19:57:54Z
finished: 2026-12-20T20:06:23Z
exit: 0
tokens: input=40 cached=3155992 cache_write=294274 output=49365
turns: 78
cost_usd: 7.31
verdict: pass
commits:
tests:
screenshots:
---
Batch review of `batch/catalog` against `main`: BUG-73, BUG-67, BUG-79, STR-15, STR-21, STR-24 and STR-16, plus the two planning merges. I read the whole diff file, the trusted stories, rules, PRD and mockup, and the batch's review and QA reports. I ran no tests, because this role is read-only.

There is no critical or high `fix` finding and no invalid locked-test change, so the verdict is `pass`. Three findings go to the founder, four low `fix` findings go to the backlog, and three are set aside. No bug filed in this batch is rated below the defect guide, and the diff does not add "Re-rate every open bug."

**Test changes**

test-change: bd5c4db valid Only adds one test and three imports. Nothing skips, returns early or deselects.
test-change: 6cf4c15 valid Only adds one test.
test-change: 64c9437 valid The mockup names four sample people (`docs/mockup.html:361`, `:450`, `:610`, `:611`), so only data that contradicts it passes the old count of 2 and the name "Theo Lind". Each changed check is as exact as before.
test-change: 88728ed valid Lines are only added. A countdown that follows the server cannot obey a browser-only clock, and STR-15 asks for this change by name.
test-change: 393890f valid With bids on the sample lots, the last log entry is no longer "opened". `assert_opened` still checks sequence 1, the fingerprint and the starting price (`api/tests/auctions/test_opening.py:116-136`).
test-change: 50cf200 valid Only adds a check.
test-change: 86f369f valid 2,001 to 2,024 minutes is more than a day, so the lots had ended before they were added. Only a list that shows ended lots passes the old line.
test-change: 44988be valid Adds two waits and a counter. Both tests are stricter.
test-change: 1f6d81e valid Only helpers changed. The error came from the test's own session, so no app code can change it.
test-change: dae915e valid Both lines hold: `web/e2e/confirm-email.spec.ts:19` finds every `status` inside `main`, so a second one while the catalog loads breaks STR-8's tests. See finding 2.
test-change: 3cdc77b valid STR-24 gives lots 1304, 1310 and 1302 bids, so "$5,000" and "0 bids" pass only without them. The "0 bids" check moved to a lot that has none.
4916943 was put back exactly by 01eae07, so it needs no ruling.

**Founder**

1. Planning commits 182ea77 and 3041082 · `rules/fastapi.md:34` and `:53`, `rules/nextjs.md:40`, `docs/prd.md`: rule files and five PRD criteria changed
Label: founder
Severity: low
Category: prd
Problem: rule 19 gains the two link checks, and both rule files gain "Stop only the servers you started". REQ-1 AC4, REQ-2 AC4, REQ-3 AC9, REQ-5 AC4 and REQ-16 AC2 changed.
Reason: rule-file changes are always founder findings. Each one matches an answer of yours quoted in `docs/prd.md`, and I found no other change to rules, kit files, `.github/`, `checks/`, `release.config` or `docs/spec.md`.
Recommendation: confirm at the merge.

2. STR-15, STR-8 · `web/components/catalog/catalog.tsx:31`, `docs/mockup.html:426`: the placeholder cards are a `group`, and the mockup makes them a `status`
Label: founder
Severity: low
Category: prd
Problem: STR-15's own locked test asked for the mockup's `status`, and that contradicted STR-8's tests. The builder changed the STR-15 test (dae915e) and left the mockup's role. AGENTS.md sends a test that contradicts another story to the founder, and this one was settled without you.
Reason: the choice is yours to make. Nothing on screen differs, and a busy status is not read out.
Recommendation: accept `group`. The other way is to keep the mockup's role and narrow STR-8's locator with a test change.

3. STR-15 · `.gitleaksignore:1`: one exception in the secret scan
Label: founder
Severity: low
Category: prd
Problem: the line makes Gitleaks skip one finding: commit 7b12852, `api/tests/listings/test_browse.py:198`, rule `generic-api-key`.
Reason: it concerns secrets, so it is not set aside. It is well under 30% likely to harm: the value is a made-up bid token in a test, and the line names one commit, file, rule and line. Your approval is quoted in commit 24c0b2e but not in `docs/prd.md`.
Recommendation: accept it.

**Fix (backlog, none blocks)**

4. STR-15, STR-16, STR-21, STR-24 · `api/app/listings/browse.py:44`, `api/app/listings/lot_view.py:84`, `api/app/listings/my_listings.py:49`, `web/components/bid-panel/bid-panel.tsx:19-35`, `web/components/my-listings/my-listings.tsx:67`: four stories give three answers to "is this auction still live?"
Label: fix
Severity: low
Category: prd
Problem:
- The catalog leaves a lot out once its end has passed.
- The bidding API refuses it with "This auction has ended." (`api/app/auctions/bidding.py:88`).
- My listings and the lot page still show it as Live, with "0s" and "The next bid must be …".
- Nothing closes an auction until STR-32. Sample lot 1304 reaches this state 12.5 minutes after a load.
Reason: certain. Each review set its own part aside, and together they show one lot three ways. No late bid is accepted. BUG-92 holds the lot page, but the My listings part is not filed (STR-21's second review, finding 5).
Fix: add My listings to BUG-92. Give STR-25 a note that the bid form must not be offered on a lot past its end.

5. BUG-73, STR-15, STR-24 · `api/app/storage.py:106`, `api/app/schemas/pages.py:12-14`, `api/app/schemas/bids.py:13-14`: rule 26 is bent three times
Label: fix
Severity: low
Category: prd
Problem: rule 26 of `rules/fastapi.md` says a handler re-raises, returns a defined error response or reports to Sentry. Each of these catches a named error and carries on with a value: a stored file, a page number or 0.
Reason: a broken rule, and certain. None misbehaves today. Only the third is filed (BUG-86), and the pattern is now there to copy.
Fix: widen BUG-86 to all three. Or the founder amends rule 26 to allow a handler that turns a named, expected error into a defined value.

6. STR-15, STR-16, STR-21, STR-24 · `api/app/listings/browse.py:51-62`, `api/app/listings/photos.py:82-92`, `api/app/listings/lot_view.py:85`: the same logic is written three times, and the copies already differ
Label: fix
Severity: low
Category: prd
Problem:
- **First photo:** written three ways. If a published lot had no ready photo, the catalog would drop it but still count it, My listings would answer 500 (`api/app/schemas/my_listings.py:14`), and the lot page would raise an index error.
- **Bid count wording:** "1 bid" or "n bids" is written out in `lot-card.tsx:48`, `lot-dialog.tsx:45` and `my-listings.tsx:52`, outside `web/lib/format.ts`.
- **Who the seller is:** the lot page compares account IDs, and bidding looks for bidder number 0 (`bidding.py:72`). They agree because `scheduling.schedule` always adds that row.
Reason: certain from the code. Nothing is wrong today, because photos change only on drafts and publishing needs every photo ready. STR-22 lets a seller edit a published listing, and that is when the first case can happen.
Fix: use `photos.first_of` in all three, and add one bid-count function to `format.ts`. Add a note to STR-22.

7. BUG-67, BUG-79, STR-24 · `README.md:49`: a local database loaded before this batch is now wrong in several ways
Label: fix
Severity: low
Category: prd
Workaround: name a new database in `POD_DATABASE`, then run `bin/setup`, `bin/sample-admin` and `bin/sample-data`.
Problem:
- It gains a second Eames chair, so it holds 14 lots.
- Theo stays "Theo Lind" and keeps every lot.
- The old lots' photos are no longer put back.
- `bin/sample-data` can stop with the "too fast" refusal (BUG-90).
- The README gives the steps above only as a way "to see all 12 again".
Reason: each was set aside as local-only, which is right one at a time. Together they make an older database unusable for the batch demo. No user's data is involved.
Fix: say in the README that a database loaded before this batch needs replacing, and use a new one for the demo.

**Set aside**

8. STR-15, STR-16, STR-21, STR-24 · `web/e2e/browse.spec.ts:17-56`, `web/e2e/lot.spec.ts:23-105` and `:263`, `web/e2e/my-listings.spec.ts:17-36` and `:177`: test helpers are copied between stories
Label: set aside
Severity: low
Category: test
Problem:
- The SQL runner, `checkScreens`, the add-lots statement and the API stand-in each have two or three copies. `checkScreens` already differs: 1440 pixels in one file and 1280 in the other two.
- The API tests have four ways to add a lot, in `test_bidding.py`, `test_browse.py:32`, `test_lot_view.py:34` and `test_my_listings.py:20`.
- `test_opening.py` has its own `in_ms`.
Reason: no check is wrong. The files are locked, so merging the helpers needs a test change that costs more than it saves now.

9. STR-16, STR-21 · `web/e2e/lot.spec.ts:76`, `web/components/lot-dialog/lot-dialog.tsx:89`: two things the batch does and no test checks
Label: set aside
Severity: low
Category: test
Problem:
- The card says it opens "anywhere", but the test presses only the photo. The second STR-16 review asked QA to press the price and the countdown, and the QA report does not say it did.
- My listings links to sold, unsold and cancelled lots. The lot page then shows "Last price", which is the builder's wording and untested.
Reason: under 70% likely to be wrong, since the link's `::after` covers the card. Closed lots are STR-32's work.

10. STR-24, STR-15 · `api/tests/auctions/test_bidding_parallel.py:92-100` and `:157`, `.pod/reports/STR-15-ci-20261220T162054Z.md`: leftovers
Label: set aside
Severity: low
Category: test
Problem:
- The parallel test still patches the private `entries._lock_held` and prints timings, though BUG-58 now holds the numbers.
- The CI note has no report header, and `ci` is not a role in AGENTS.md.
Reason: the story asked for the measurement, and neither does harm. I found no debug code, dead code or secrets in the app.

**Checked, no finding**

- **Tests first:** each of the seven `Tests:` commits is listed before its code.
- **Access between accounts:**
  - My listings filters by the signed-in seller.
  - The lot's answer gives a signed-in person only their own standing and maximum.
  - A bid token finds only that bidder's own bid.
  - The catalog tells the leader no more than a visitor.
  - `seller_id` is public under the privacy table.
- **Data changes:** there is no Alembic revision in the batch. The bid limit's query uses the index on `auction_bidders.user_id`.
- **Shared page number:** STR-15's change now gives the admin log its last page for a number over 1,000,000, which is what `api/app/admin/log_view.py:37` says it does.
- **Browser test ports:** `lot.spec.ts` and `my-listings.spec.ts` share two ports, which is safe with `workers: 1` in `web/playwright.config.ts:16`.
- **Open bugs:** BUG-77 to BUG-92 are rated within the guide, and each lower core-flow rating has its `Workaround:` line.

**Not checked**

- The build reports' 845 passing tests.
- Screenshots.
- What each commit holds on its own, beyond the diff file.
