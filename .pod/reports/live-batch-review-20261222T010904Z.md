role: batch-review
story: live
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-22T01:09:05Z
finished: 2026-12-22T01:16:50Z
exit: 0
tokens: input=38 cached=3448801 cache_write=317985 output=44389
turns: 64
cost_usd: 7.55
verdict: pass
commits:
tests:
screenshots:
---
Pass. There is no critical or high `fix` finding and no invalid locked-test change. One founder finding from the first batch review is still unanswered.

This is the second batch review of `batch/live`, after BUG-133. I read the whole diff (STR-20, STR-22, STR-26, STR-27, STR-29, STR-41, BUG-112, BUG-133), the trusted stories, rules, PRD and mockup, and the review and QA reports for these stories. I ran nothing: this role is read-only.

- BUG-133 holds across the batch. The amount and whether the warning shows depend only on the public price and the viewer's own maximum (`api/app/auctions/leader_raise.py:16-23`). The README, STR-26 and the PRD agree.
- BUG-112 holds. Only an admin who is not suspended gets the count, the field is left out for everyone else, and nothing caches the answer.
- Every `Tests:` commit comes before its code. The one invalid test change (168de93) was put back by 470bfbb. Its valid re-add (1f8828b) therefore lands after its code (b880903), which does no harm.
- No kit, rule, agent-configuration, `.github/`, `release.config` or check-script file changed. The `Full tests on:` line is untouched. `docs/spec.md` changes one sentence, for BUG-97.
- No migration, secret or debug code.
- The bugs filed in this batch (BUG-112 to BUG-136) are rated within the defect guide. The diff does not add "Re-rate every open bug."

Findings: 1 founder, 1 fix (medium, for the backlog), 4 set aside.

Test-change rulings (all upheld)

- c2f52e4 (STR-27) valid. The rename lets the shadowed test run, and the rewrapped assert compares the same values.
- 17dde98 (STR-22) valid. The test read an expired row after its own rollback.
- d610561 (STR-10's file, for STR-22) valid. STR-22's note allows photo changes on a published listing, and only a special case for the test's auction-less row passes the old check. Its `Why:` overstates the cover that remains: see finding 5.
- 0d2e31f, 5fb48f1, 1f8828b (STR-22), 0fb0658 (STR-27), d8ef619 (STR-29), 5970846 and 26c5430 (BUG-133) valid. Additions only; nothing skips, returns early or deselects a test.
- a41598e (STR-46's files, for BUG-112) valid. It follows the founder's decision quoted in `docs/prd.md` and REQ-8 AC4.
- 70d9597 (STR-41) valid. The story's "Anyone who watches or bid on a lot gets an ending-soon email once" supports it. It removed the only check of a first bid in the last hour: see finding 1.
- 102b676 (STR-29) valid. Node could not load the file, and no assertion changed.
- 79fa6b3 (STR-26's files, for BUG-133) valid. Only the old exact-rise code passes the old checks, and the PRD's "Leader's raise" assumption now forbids it.
- 154dbb3 (BUG-133) valid. It is ruff's wrap of one assertion with the same value.

Founder finding

1. STR-41. `api/app/notify/due.py:37`, `api/tests/notify/test_bidding_emails.py:240-256`.
   - Problem: a person whose first bid or watch comes in the last hour gets "ends within 1 hour", even seconds before the close. With STR-27, every new bidder in an extended close gets one. No test covers the case either way.
   - This was founder finding 2 of the first batch review and finding 1 of STR-41's review. `docs/prd.md` records no answer.
   - Label: founder. It decides who gets an email, and the story's sentence and its matrix row ("Only at 60, once") can be read both ways.
   - Recommendation: keep sending, as the story's sentence says, and add a test that a first bid in the last hour gets exactly one email.
   - Severity: low
   - Category: prd

Fix finding (backlog; does not block)

2. STR-26 with STR-27 and STR-29. `web/components/lot-dialog/lot-dialog.tsx:89`, `web/components/bid-review/bid-review.tsx:49`.
   - Problem: the bid form keeps the lot as loaded, so the review's time left counts to the end the page loaded with. After another bidder's late bid extends the auction, the lot's own countdown shows the new end. The review still counts down the old one and stops at 0s while bidding goes on.
   - REQ-3 AC10 puts the time left in the review, and REQ-5 AC1 has the end update on every open page. STR-29's review set aside the stale form for its suggested amount only, and STR-30's story does not name this.
   - Label: fix. It happens in every extended close for a bidder who opened the lot before the extension. No wrong bid results: **Confirm bid** still works.
   - Fix: give the review the live end (`useLive`) while the rest of the form keeps the loaded lot. Add a browser test that extends the lot during a review.
   - Workaround: confirm anyway, or close the review and read the lot's countdown.
   - Severity: medium
   - Category: core-flow

Set aside

3. STR-29. `api/app/live/listener.py:51`, `api/app/live/hub.py:114`.
   - Problem: the listener retries only `OperationalError`. Any other error ends live updates on that API copy with no log, and the health check stays green. A failed state read also drops that change without a retry. No bug holds either.
   - Label: set aside. Both need an unexpected error, well under 70% likely. I recommend STR-31 log and retry here.
   - Workaround: restart the API copy.
   - Severity: medium
   - Category: core-flow

4. BUG-111 (not filed in this batch). `web/e2e/search.spec.ts:147`.
   - Problem: batch QA saw this locked test fail 4 of 9 runs on `batch/live` against 2 of 9 on `main`. It also failed once each in the BUG-112 and BUG-133 fix runs. The bug's own text says it rates high once CI fails on it.
   - Label: set aside. The cause is in `main`, the samples are too small to show this batch made it worse, and CI passed at 2d9ae1b. I recommend fixing BUG-111 before the next batch.
   - Workaround: rerun.
   - Severity: medium
   - Category: test

5. STR-22. `api/tests/listings/test_editing.py:269`.
   - Problem: no test checks that adding or removing a photo is refused on an Unsold or Cancelled listing. Only the save is tested, though d610561's `Why:` cites this cover.
   - Label: set aside. Photos and the save share `scheduling.hold`, which the save test covers. BUG-129's fix should add the photo cases.
   - Severity: low
   - Category: test

6. Batch-wide. Commits c2f52e4, 17dde98, 0d2e31f, d8ef619, 102b676 and 154dbb3.
   - Problem: six test changes repair tests that could not load, run or pass lint as first committed. Each is valid alone. Together they show tests-first commits made without running the file, which leans on `Test-change:` more than the lock intends.
   - Label: set aside. No check was lost. I recommend builders collect and lint new test files before the `Tests:` commit.
   - Severity: low
   - Category: test

Open bugs from this batch that I rechecked and that stand as filed: BUG-113 to BUG-117, BUG-119 to BUG-132 and BUG-136. BUG-128 already includes the edit's missing NOTIFY, and BUG-123 both README lines and JRN-12.

Earlier set-aside findings I rechecked against the whole batch, which still do no harm together:

- STR-22 review 3, 4, 5 and 7: the lock held during photo deletes, the edit page opened by address, **Edit** on an ended lot, and the 2-second start in a test.
- STR-26 review 4 and 5: the moved-price message, and the token kept through **Edit bid**.
- STR-27 second review 2: a retry's receipt counts to its own bid's end.
- STR-29 review 4 and 6: a brief stale state, and where the live models sit.
- STR-41 review 3: a queued ending-soon send at the close.
