role: batch-review
story: verify-pay
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-24T20:30:33Z
finished: 2026-12-24T20:40:47Z
exit: 0
tokens: input=54 cached=4332265 cache_write=391685 output=50816
turns: 78
cost_usd: 9.62
verdict: changes
commits:
tests:
screenshots:
---
Batch verify-pay (STR-35, STR-44, STR-48, STR-61, STR-67) reviewed from the diff file, the trusted stories, rules, PRD and spec, and each story's review, QA and CI reports. I ran no tests or commands: this role is read-only, and the results cited come from those reports.

One finding blocks: BUG-235, filed in this batch as medium/test, has failed CI by chance twice, which guides/defects.md rates high/deploy (finding 1).

Passed:
- Every story's `Tests:` commit comes before its code.
- All 14 locked-test changes hold up against the diff.
- No cross-account access found.
- No migration, kit file, rule file, agent configuration, `.github/`, `release.config` or check script is changed, and the `Full tests on:` line is untouched.
- No debug code or secrets found.

Three `founder` findings need a decision at the merge stop (2, 3, 4). Four low `fix` findings go to the backlog (5, 7, 8, 9). Three are `set aside` with reasons (6, 10, 11).

Findings

1. BUG-235 is rated below the guide, and the test it names fails CI by chance
Stories: STR-44 (the test), found on STR-48's pull request
File: stories/BUG-235.md, lines 3-4; api/tests/payments/test_payment.py, lines 497-503
Problem: `test_only_stripes_references_are_kept_with_no_card_details` looks for the text "4242" in every row of every table. It matched the microseconds of a `procrastinate_events` timestamp on PR #107 (head 5ef8e62) and again on PR #109 (head 0e2bf8b). The bug's own line 14 records "Two failures in three CI runs." guides/defects.md says a test that has failed CI by chance more than once is at least high, and that a test defect that breaks CI is deploy. The bug's right lines are:
Severity: high
Category: deploy
Label: fix
Reason: Above 90% likely and harmful. Both failures are in the CI reports, the guide's wording is explicit, and every later pull request can fail at random until it is fixed. The fix is to correct the two lines in BUG-235 and to change the test to search for the whole card number and the card fields' names, or "4242" only where no digit sits on either side. That is a locked STR-44 test, so the commit needs a `Test-change: STR-44` trailer.
Severity: high
Category: deploy

2. A severity rule was changed through story Notes, by an agent ruling for the founder
Stories: every unstarted story (commit f54dcb2); the rulings touch STR-35, STR-48 and STR-67
File: stories/STR-*.md Notes (diff commit list, lines 8581-8582); also lines 8407, 8498, 8574, 8589 and 8664
Problem: Commit f54dcb2 puts a "Founder instruction for review and QA" in the Notes of every unstarted story that replaces the guide's "at least high" list for visual defects. guides/defects.md allows severity overrides only through `severity.<category>` in pod.config and `## Bug severity` in rules/project.md, and neither is changed. Story reviews will follow the Notes while CI and batch review follow the guide, so the two will disagree on later batches. Five rulings in this batch are also recorded as "Opus 5.6, deciding for Allan" rather than in the founder's own words: msg_f3bc72dd7689 (STR-48 may resume), msg_e65603c9485f (BUG-181 in STR-35 round 2), msg_62a8f7b29eb7 (STR-48 thumbnail round and the visual rule), msg_5896a047aa3d (STR-67 added to the batch) and msg_3b000d9a3464 (STR-36 owns BUG-225 and BUG-227).
Label: founder
Reason: The proper route is a kit change, which is the founder's to make, and only the founder can confirm rulings made in their name. I found nothing in the code that depends on these rulings being wrong. Recommendation: confirm the five rulings at the merge stop, and either add the visual rule to pod.config or rules/project.md or remove it from the Notes.
Severity: medium
Category: prd

3. The fingerprint formula changes with no migration, so existing logs stop verifying under the new code
Stories: STR-35
File: api/app/log/fingerprints.py; web/lib/verify/fingerprints.ts; no file under migrations
Problem: The log now uses the founder's formula (REQ-19). Rule 16 of rules/fastapi.md forbids rewriting stored fingerprints, so entries written before this batch cannot be converted. The `lotline_review` database (278 entries, 8 closed auctions) would fail `bin/verify-all` and the page's checks if it ever got this code.
Label: founder
Reason: About 10% likely to cause harm. The PRD records the founder's "this is ok with me" for treating `lotline_review` as a development copy that stays on old code, and spec.md line 529 says nothing is deployed. It is a data change that cannot be undone, so under the 70% rule it goes to the founder rather than being set aside. Recommendation: merge, never point this code at `lotline_review`, and use a fresh database for the next demo.
Severity: critical
Category: data

4. Two payment findings from the STR-44 review still wait for the founder
Stories: STR-44
File: api/app/payments/checkout.py (lines as given in the STR-44 review report, findings 6 and 7)
Problem: (a) Checkout sessions are created with no margin under Stripe's 24-hour cap. (b) A Stripe call can take about 40 seconds while holding the order's row lock, against the browser's 10-second limit, and a new client is made for each call. Nothing in the other four stories changes either one.
Label: founder
Reason: The story review put them at 10% and 15%. Payments findings below 30% go to the founder and are never set aside. Recommendation: accept both for test mode and file one low bug to fix before live keys are used.
Severity: low
Category: core-flow

5. The sample order cannot be paid as loaded
Stories: STR-44
File: the sample data under api/app/seed/; README.md "To pay" (line 81)
Problem: The Technics order's deadline is already past when the sample data is loaded, so the payment walkthrough needs an SQL update of `pay_by_at` first. The STR-44 review noted it, the fix sits outside the story's Files, and no bug was filed. Once STR-45 marks overdue orders Unpaid, the sample data will have no payable order at all.
Label: fix
Reason: About 75% likely to be a real defect. It has a documented workaround and touches only local sample data, so it is a backlog item, not a blocker.
Severity: low
Category: prd

6. `bin/verify-all` trusts the file's own status and lot number
Stories: STR-35 (same gap BUG-181 closed on the page)
File: bin/verify-all, lines 57-66; bin/live-check uses it with `--newest`
Problem: The script reads each lot's number and status from the list, but passes only the file to the verifier and never compares them. A lot listed as sold whose file says `live` or `scheduled` with no entries exits 0 and prints "Pass: lot N (sold)". The page now refuses exactly that case. `bin/verify-all` is the launch gate in REQ-16 AC11 and docs/deploy.md.
Label: set aside
Reason: About 15% likely. It needs the API to serve a file that disagrees with its own list, and nothing in the diff does that. STR-35's second review set it aside and recommended a backlog bug, but none was filed. I recommend filing one, because this is the check the founder signs at launch.
Severity: low
Category: prd

7. The verifier and the dialog do not use REQ-10 AC9's sentence for an Unsold result
Stories: STR-35 (verifier); STR-33's dialog, unchanged here
File: tools/verifier/verify.mjs, line 51; web/components/verify-result/verify-result.tsx, line 145
Problem: Both say "No bids, so there is no winner." REQ-10 AC9 (prd.md line 576) gives "No bids, so there is no winner or price." for the Unsold result. The shorter sentence belongs to the lot page (prd.md line 517). tools/verifier/verify.test.mjs line 57 locks the shorter one in.
Label: fix
Reason: About 75% likely: the PRD text is exact and the shipped text differs. It is wording only, so it goes to the backlog. The STR-35 review set it aside and no bug exists. The fix needs a `Test-change:` trailer.
Severity: low
Category: prd

8. The README walkthrough no longer matches the catalog after STR-67
Stories: STR-67
File: README.md, lines 57 and 61
Problem: The text says to choose **Cameras**, enter $2,600 "as the highest price", and choose **Scheduled** or **Closed** "under **Show**". STR-67 moved these controls into the Filters panel with Apply, which the walkthrough never mentions. The STR-67 review set it aside.
Label: fix
Reason: About 75% likely that someone following the README cannot find the controls as described. It is docs only, for the backlog.
Severity: low
Category: prd

9. A removed lot still shows a "Last price" block
Stories: STR-48
File: the cancelled-lot view of the lot page (STR-48 final QA report, defect 2)
Problem: A lot removed by an admin shows a "Last price $660" block, with its code on a second line. QA reported it as a defect and no bug was filed.
Label: fix
Reason: QA observed it, so it is real. It is cosmetic, for the backlog.
Severity: low
Category: visual

10. The same small helpers are written more than once across the batch
Stories: STR-48, STR-61, STR-44
File: web/components/admin-listings (`bids()`) against `bidCount` in bid-receipt and live-lot; `priceLabel` against the helpers in lot-dialog.tsx; `apiBid`, `bidAs` and `cuttable` in both web/e2e/bid.spec.ts and web/e2e/bid-refused.spec.ts; the `QUEUE_SECONDS` loop in three API routers
Problem: Duplicated logic that can drift.
Label: set aside
Reason: The copies agree today and no behaviour is wrong, so this is upkeep, not harm. I'd fold them together the next time a story touches those files.
Severity: low
Category: prd

11. Two older flaky tests are one CI failure away from the same rating as BUG-235
Stories: not from this batch (BUG-159; BUG-168, web/e2e/cancel-listing.spec.ts line 112)
Problem: BUG-159 has one chance CI failure plus local repeats. cancel-listing.spec.ts:112 failed 3 of 4 local runs in STR-48's QA. A second chance failure in CI makes either one high/deploy.
Label: set aside
Reason: Neither was filed in this batch and the diff does not add "Re-rate every open bug.", so I did not re-rate them. BUG-234, filed in this batch, has failed CI once only and its rating holds.
Severity: medium
Category: test

Notes for the founder
- Bug ratings: the other bugs filed in this batch (BUG-214 to BUG-234) match guides/defects.md. BUG-216 (medium, core-flow) has an operator workaround. BUG-225 is medium by the founder's ruling and assigned to STR-36.
- Spec decisions: the batch departs from two, and both are already filed with ratings that hold. BUG-229: Filters is not in the shared Dialog at 740px and below (spec.md line 371). BUG-217: cards-only is left to the Stripe Dashboard (spec.md line 502).
- Docs: the batch changes docs/prd.md (REQ-8 AC9 and two founder's-words records, including "option B is fine for stripe") and the Stripe line in docs/spec.md. Both match the trusted snapshot.
- Bugs left open: BUG-170, BUG-177 and BUG-190 rightly stay open, as their fixes need files outside the stories' Files. BUG-104, 155, 175, 186, 193 and 204 are marked fixed. BUG-181, 99, 108 and 205 are fixed in part.
- Locked-test changes: 7d32e1f, 9b24c22, 2887669, eef6f5b, fe26f8f, a13841b, cedb1f5, cdc4ce7, a8e022d, 124369e, f120f73, 88782bb, b1a7680 and 8f82331 were each read against the diff. Every removed or changed assertion is replaced by an equal or stricter one, and no skip, only or xfail was added.
- Payments and admin paths checked:
  - Payment routes are buyer-only (the seller gets 403, others 404).
  - The webhook verifies the signature on the raw body before reading it.
  - A new Checkout session is made only when the last one has expired, under the order's row lock.
  - Settling is idempotent.
  - The admin routes require an admin and CSRF.
  - A removal's reason is stored only in `admin_actions`.
  - The Stripe stand-in refuses to load outside local.
