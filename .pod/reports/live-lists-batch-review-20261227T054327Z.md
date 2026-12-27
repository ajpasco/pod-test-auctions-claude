role: batch-review
story: live-lists
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-27T05:43:28Z
finished: 2026-12-27T05:55:00Z
exit: 0
tokens: input=50 cached=3369788 cache_write=391564 output=57099
turns: 93
cost_usd: 9.67
verdict: pass
commits:
tests:
screenshots:
---
Read the whole diff (12,714 lines), the eight stories (STR-37, STR-63, STR-64, STR-69, STR-72, STR-79, BUG-309, BUG-311), their review and QA reports, the PRD, spec, mockup and both stack rule files. This role is read-only: no tests or project commands were run, and nothing was changed.

No critical or high `fix` finding and no invalid locked-test change, so the verdict is pass. No finding was fixed in this review. One low `fix` finding goes to the backlog; the rest are set aside with reasons below.

Test changes

test-change: 9a11ba8 valid. Only adds the STR-69 menu test to features.test.ts.
test-change: 2dfd079 valid. REQ-29 AC3 names the first link "Auctions"; code that passes the old test breaks that criterion.
test-change: c0896ec valid. Only adds STR-37's close-queues-publishing tests.
test-change: 411e387 valid. The first publishing test counted the sweep's own tasks; it now counts only the publishing, and the check is not loosened.
test-change: 890176f valid. The seed starts the Technics lot at $400 (api/app/seed/closed.py:21); the $300 is the mockup's sample content.
test-change: fbb220d valid. Re-adds STR-63's tests after put-back 7e8da9a; additions only.
test-change: 0744000 valid. The stand-in API matches /api/my-listings with or without a query, which the page now always sends.
test-change: 4fa361d valid. Only adds tests for the round 1 empty-page finding.
test-change: 24cf6b5 valid. Only adds the BUG-309 regression test.
test-change: d2b44d4 valid, both lines.
- Focus ring 6 pixels (BUG-307): web/styles/global.css:94-97 gives 3 + 3, and the new check is stricter than the old one.
- Curly apostrophe (BUG-296): docs/mockup.html:470 and 474 have it.
test-change: c88596b valid. The lowest photo is 60 pixels after BUG-288, which STR-79 ordered.
test-change: d44b512 valid. Adds STR-64's tests, and adds `ends_at` to one expected answer; the spec gives the profile lot that field.
test-change: 1e26621 valid. Formatting only.
test-change: 781b4fc valid. REQ-10 AC9 gives the Unsold sentence and two checks; the old test expected five.
test-change: f0e924f valid. Same AC9 sentence on the published lamp.
test-change: 9cfb939 valid. REQ-25 and docs/spec.md add `closed_at` to the card.

Put-backs dd49e7d (of 983d579) and 7e8da9a (of 8bd0150) were checked by run-role and need no ruling.

Findings

1. Stories: STR-72, BUG-249, BUG-250, BUG-252
File: stories/BUG-249.md, stories/BUG-250.md, stories/BUG-252.md (header lines; BUG-252.md:13)
Problem: STR-72 fixed BUG-249 and BUG-250, and made the Unsold result show two checks, which is the page half of BUG-252. None of the three files has a `Status:` line, and BUG-252 still carries a "Seen again" note that is now out of date. A later bug batch would pick up work that is already done.
Label: fix. The story files and the merged code disagree.
Likely: 90%
Severity: low
Category: prd

2. Stories: STR-37 (BUG-318, BUG-320, BUG-322, BUG-323)
File: api/app/tasks.py:135-142, api/app/log/publishing.py:71 and 77, api/app/log/due.py:11
Problem: four findings set aside one by one add up. While the token is refused or GitHub is down, the minute sweep queues a publication for every closed auction with no copy. Each run retries five times and logs an ERROR, so alerts grow with the number of closed auctions. The test covers only the first attempt, and the "GitHub down, then sweep" test uses a fresh queue.
Label: set aside. Nothing is lost and the copies publish once the token works; fix the four bugs as one story.
Likely: 60%
Severity: medium
Category: deploy

3. Stories: STR-37
File: api/app/log/publishing.py:77-81
Problem: the spec says the task "does nothing" when the file exists. When the existing file differs, the code records it, and the lot page then links it under the "must be the same" sentence.
Label: set aside. Already filed as BUG-319 at medium, which fits: it needs a write to the repository from outside the app, and it is logged as an ERROR.
Likely: 20%
Severity: medium
Category: prd

4. Stories: STR-63, STR-64, STR-72
File: api/app/auctions/my_bids.py:108, api/app/listings/my_listings.py:85, api/app/listings/watches.py:62, api/app/accounts/profiles.py:110, api/app/listings/browse.py:133; web/app/(account)/my-bids/page.tsx:21, web/app/(account)/watchlist/page.tsx:21, web/app/(sell)/my-listings/page.tsx:23, web/app/(public)/profiles/[account]/page.tsx:33
Problem: the page-count formula, the two-statement total and rows, the "past the last page" redirect and the "Last known" handling are each written four or five times. Two paging shapes exist: `ListPageOut` sends a null page and `ProfileOut` leaves the fields out.
Label: set aside. All copies behave the same today and are tested. BUG-316 and BUG-317 must be fixed in every copy; a shared helper belongs in those fixes.
Likely: 40%
Severity: low
Category: prd

5. Stories: STR-63, STR-64
File: web/e2e/my-bids.spec.ts:315 and 392, web/e2e/my-listings.spec.ts:221 and 291, web/e2e/profile.spec.ts:311 and 409, web/e2e/watchlist.spec.ts:497 and 598
Problem: `addCopies`, `cuttable` and `bid` are copied into four specs; `cuttable` now has eight copies in web/e2e.
Label: set aside. The copies are test helpers and nothing fails because of them.
Likely: 30%
Severity: low
Category: test

6. Stories: STR-37, STR-63, STR-69, STR-72, STR-79
File: about 17 files outside their story's `Files:`.
- STR-37: api/app/tasks.py, README.md
- STR-63: api/app/auctions/opening.py
- STR-69: web/e2e/browse.spec.ts
- STR-79: web/components/receipt-found.tsx and two specs
- STR-72: receipt-check, bid-receipt, button.tsx, catalog-controls/view.ts, lib/verify/checks.ts and three test files
Problem: these files are named by no story. STR-72 and STR-79 both edited receipt-found.tsx.
Label: set aside. Each build report gave its reason, the story reviews accepted them, and the two edits to receipt-found.tsx do not conflict in the final file.
Likely: 15%
Severity: low
Category: prd

7. Stories: STR-72, STR-63, STR-79
File: api/app/ops/errors.py:10, web/e2e/my-bids.spec.ts:356, web/components/lot-dialog/lot-dialog.tsx:36
Problem: leftovers. `NotAvailable` is now used only by api/tests/support/checks_app.py:69. `const pythonCode = python` is an alias with no purpose. The dead `styles.dialog` is BUG-326 and the duplicate `closed_at` is BUG-342.
Label: set aside. Dead code with no effect on behaviour; two of the four are already filed.
Likely: 90%
Severity: low
Category: prd

8. Stories: STR-64, BUG-331
File: web/components/profile/profile.module.css (`.middle h2`)
Problem: STR-64 moved the Listings `h2` inside a `<section>`. BUG-331's suggested fix, `.middle > h2`, would now leave that heading unstyled.
Label: set aside. Nothing is wrong today; whoever fixes BUG-331 needs to know.
Likely: 50%
Severity: low
Category: visual

9. Stories: STR-63, STR-64, STR-72
File: web/e2e/watchlist.spec.ts, web/e2e/my-bids.spec.ts, web/e2e/my-listings.spec.ts, web/e2e/profile.spec.ts
Problem: many live checks allow one second, and the 101-lot live test has 5-second and 0.5-second windows. They may fail on a slow GitHub runner.
Label: set aside. Unproven: every QA run passed and I ran nothing.
Likely: 30%
Severity: low
Category: test

Still open as filed, with ratings that match guides/defects.md:
- BUG-128 (medium, core-flow): half fixed, because opening.py now sends the notification.
- BUG-324 (medium, core-flow): My bids rows leave page 1 on close.
- BUG-337 (README still has the old Unsold sentence and five checks).
- BUG-331 (medium, visual).

Checks with nothing to report:
- Story conflicts: none in the final files.
- Stack rules: none bent for one story or broken by the batch.
- Data changes: no migrations.
- Cross-account data: lists and counts filter by the signed-in user, the published file holds bidder numbers only, and the GitHub stand-in is mounted only in api/local.
- `Tests:` order: tests come before code in all eight stories. fbb220d follows a2c8045 only as the round 1 put-back remedy.
- Open bug ratings: BUG-309 to BUG-342 are not under-rated.
- Protected files: no kit, rule, agent-config, .github, release.config, check-script or `Full tests on:` change.

One note outside the checks: BUG-309's review report has stray text between `cost_usd` and `verdict` in its header.
