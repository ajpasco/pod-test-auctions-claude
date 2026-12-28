role: batch-review
story: notices
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-27T21:22:57Z
finished: 2026-12-27T21:31:17Z
exit: 0
tokens: input=42 cached=3103197 cache_write=300478 output=47321
turns: 71
cost_usd: 7.32
verdict: changes
commits:
tests:
screenshots:
---
Changes. I read the whole diff file (STR-59, STR-70, STR-71, STR-65), the trusted stories, PRD, spec, mockup, both rule files and every review and QA report. I ran nothing, because this role is read-only.

One blocker: BUG-360, filed in this batch as medium, meets the defects guide's overlap trigger at 390 pixels and should be high (finding 1). Nothing else blocks.

Clean:
- All four `Tests:` commits come before their code.
- All 15 locked-test changes are valid; a4867fe was put back.
- The one migration has a working downgrade.
- Both notice endpoints and the live sign reach only the signed-in user.
- Every notification row is written by `queue.add` or the sweep, and each kind's `NOTICE` subject matches its real writer.
- No kit, rule, agent-configuration, `.github/`, `release.config` or `checks/` file changed, nor the `Full tests on:` line.
- No debug code or secrets.

Fixed: none. Still `fix`, already on the backlog: findings 2 to 4 (BUG-357, BUG-356, BUG-349, BUG-350). Founder: finding 5 (BUG-351). Set aside: findings 6 to 8, each with its reason.

Test-change rulings

test-change: 868e719 valid. It only adds an import and tests to the two STR-0 files, and nothing added skips or deselects a test.
test-change: 244feff valid. It only adds revision 0008's downgrade test to test_migrations.py, and restores the heads in `finally`.
test-change: 450c326 valid. REQ-23 AC1 puts the bell between Menu and the account button, so correct code fails the old 8-pixel check; the other placement checks stay.
test-change: fdaca52 valid. `Job` has `ids` and no `args`, draft lots cannot be listed, and the old cross-account check passed only if the mark jumped past the posted ID, which breaks AC6.
test-change: 41d8b19 valid. The heading check is now scoped to the lot's dialog, which is stricter; the URL and panel-closed checks stay.
test-change: ff5a9cc valid. The bell now sits between search and the account button (AC1), so the old 9-pixel check cannot pass; the new one measures to the bell.
test-change: dfb0450 valid. It only adds two tests and two helpers to web/tests/live.test.ts, with no line removed or changed.
test-change: 661806b valid. It only adds imports, helpers and four `only=bids` tests at the end of the STR-28 file.
test-change: 855b0da valid. Only a message equal to {"notices": true} is passed over; `messages_for` and every check on other people's pages are unchanged.
test-change: 209e220 valid. It adds one wait for four rows after the reload and removes no check.
test-change: 0b3e371 valid. Only the notices sign is left out, so any lot message for the unfollowed lot still fails the check.
test-change: 113244b valid. The founder accepted Review bid below the first phone screen (docs/prd.md:296-300); only the before-scrolling check goes, and the button must still be reached inside the dialog.
test-change: 1ca64a5 valid. Same founder decision for Sign in and Send again; the order checks and the close button's 8-pixel place stay.
test-change: 1dbafff valid. The click is scoped to the Bid log dialog because the lot now has its own button (REQ-24 AC2); no check is removed.
test-change: 5de9d26 valid. It restores the "Notifications" check on all five clean pages and drops it only where the test's own bids write a notice (REQ-23 AC2, AC4).

Findings

1. STR-65. BUG-360 is rated below guides/defects.md. `web/components/dialog/dialog.module.css:32-38` and `:76-81`, `web/components/bid-log/bid-log.module.css:123-125`, `web/components/lot-dialog/lot-dialog.tsx:108-110`.
Problem: at 390 by 700 the pinned Close button covers a history row's "Sealed" and part of the time above it.
Label: fix
Reason:
- The guide makes a visual defect at least high when, at 390 pixels, parts overlap that the mockup draws apart. Mockup #b-lot draws Close in the dialog's corner, apart from the rows, and QA's own "Expected" line says so.
- The guide's only exemption is sample content. QA's "the mockup draws no scrolled state" is not one.
- The app shows this state by itself: after the receipt's **View lot**, the dialog opens already scrolled (`qa-leading-390x700-top.png`). It also shows at the position STR-65's changed tests scroll to (`qa-390x700-scrolled-to-review.png`).
- Before this batch a phone bidder reached Review bid without scrolling; now this state is on the bidding path.
- Fix: keep Close pinned, because the STR-65 short-window test needs it in view, and stop rows drawing under it once the content scrolls. Add a 390 by 700 check that no history row's text meets the button, both scrolled to Review bid and on arrival from the receipt.
- The case against: content has scrolled under the pinned button since STR-16, and QA judged it medium.
Likely: 75%
Severity: high
Category: visual

2. STR-65. BUG-357. `api/app/log/public_log.py:83-98` against `docs/spec.md:369`.
Problem: the spec decides "bid entries only, four a page … each with its revealed maximum". The build answers a closed lot's first page with the `revealed` entry and then four bids that carry no maximum.
Label: fix
Reason: a broken spec decision. The screen is right and nothing leaks, because the reveal is public after the close. The cheapest fix is the founder's: change the spec line to the built shape. The same function still reads status, bids and reveal in separate statements, though `docs/spec.md:360` wants one snapshot (BUG-97, BUG-184; likely 10%).
Likely: 90%
Severity: low
Category: prd

3. STR-65. BUG-356, with BUG-358. `web/components/bid-log/bid-history.tsx:65-69` and `:53-63`.
Problem: after a failed first-page reload, Try again loads four older bids instead of the newest. If that reload was the close's, the rows stay "Sealed" on a Sold lot, and nothing reloads afterwards.
Label: fix
Reason: REQ-24 AC3 fails after the retry. It needs a failed call first, and the full log still shows the maximums. BUG-358's race touches the same lines, so fix them together.
Workaround: close and reopen the lot.
Likely: 80%
Severity: medium
Category: prd

4. STR-70 (unchanged by STR-71). BUG-349 and BUG-350. `web/components/notice-bell/notice-bell.tsx:83-90` and `:93`; `:39-45` and `:110`.
Problem: Escape closes the panel only while focus is inside the bell's frame, so not after a mouse click in Safari or Firefox. A failed read shows "No notices yet." instead of the shared message.
Label: fix
Reason: REQ-23 AC10 and rules/nextjs.md rule 18 are broken. Both are rated within the guide.
Workaround: press the bell again; reopen the panel once the connection is back.
Likely: 85%
Severity: low
Category: core-flow

5. STR-70. BUG-351. `api/alembic/versions/0008_notices_seen.py:15-19`.
Problem: the index is built with a plain CREATE INDEX, which blocks notification writes while it builds.
Label: founder
Reason: a migration finding cannot be set aside. At this app's row counts the build takes well under a second, and revisions 0001 to 0005 do the same. Option: build it concurrently in an autocommit block.
Likely: 5%
Severity: low
Category: core-flow
Workaround: none is needed at launch.

6. STR-70 with STR-71. `web/components/notice-bell/notice-bell.tsx:39-45` and `:75-81`.
Problem: a notice that arrives while the panel is open is drawn in it but stays unseen. Only opening marks, so the dot stays on after closing until the panel is opened again. STR-71's sign makes this happen at once instead of at the minute read.
Label: set aside
Reason: REQ-23 AC6 says a notice arriving after the opening stays new, so the words allow it, and one more click clears it. With BUG-352's three races, the dot can now be briefly wrong in four ways; each corrects itself and no data is wrong. Add this to BUG-352.
Likely: 30%
Severity: low
Category: core-flow
Workaround: open the bell again.

7. STR-70 with STR-71. `api/app/notify/notices.py:89-100` and `:103-115`.
Problem: the dot compares IDs, and IDs are given at insert, not at commit. A row whose transaction commits after a newer row was marked seen never lights the dot, though `docs/spec.md:368` says it "stays new however the two calls race".
Label: set aside
Reason: the panel must be opened inside another transaction's insert-to-commit window, which is tens of milliseconds. The notice is still listed and its email still goes.
Likely: 5%
Severity: low
Category: core-flow
Workaround: none is needed.

8. STR-65, STR-70 and STR-71. `web/e2e/notices.spec.ts:24-52`, `web/e2e/notices-live.spec.ts:20-96` and `:151-166`, `web/e2e/bid-history.spec.ts:21-134`; `api/tests/live/test_notices_live.py:40-65` and `api/tests/live/test_own_status.py:39-40`.
Problem: each story wrote its own helpers to run Python or SQL in the tests' database, forget notices and close a lot. `NOTICES` and `page` are also written twice in the API tests.
Label: set aside
Reason: test-only and correct today. The risk is that the copies drift apart.
Likely: 20%
Severity: low
Category: test

Other notes for the founder
- BUG-346 to BUG-359 and BUG-361 to BUG-364 are rated within the guide. BUG-277 and BUG-343 are low, deploy, by the founder's word, inside `severity.deploy=low-critical`.
- STR-65 review's finding 4 (Ruff E402 on the mid-file imports) is not carried. Commit c1d6877 records that `uv run ruff check` passes on the file; I could not rerun it.
- `stories/STR-80.md` arrives unbuilt. Its later change to `checks/test` will be a founder finding.
