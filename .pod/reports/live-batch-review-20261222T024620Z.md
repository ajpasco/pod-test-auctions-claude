role: batch-review
story: live
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-22T02:46:22Z
finished: 2026-12-22T02:54:20Z
exit: 0
tokens: input=42 cached=3439063 cache_write=320257 output=45740
turns: 55
cost_usd: 7.64
verdict: pass
commits:
tests:
screenshots:
---
Pass. There is no critical or high `fix` finding and no invalid locked-test change. Three founder findings go to the batch stop; one of them is unanswered for the third time.

This is the third batch review of `batch/live`, after BUG-138. I read the whole diff, the trusted stories, rules, PRD and mockup, both earlier batch reviews and batch QA reports, and the BUG-138, STR-41 and STR-29 story reports. I ran nothing: this role is read-only.

- BUG-133 holds. The warning's amount and whether it shows depend only on the public price and the viewer's own maximum (`api/app/auctions/leader_raise.py:16-23`).
- BUG-112 holds. Only an admin who is not suspended gets the count, everyone else gets no field, and the page's call is `no-store`.
- Every `Tests:` commit comes before its code, including BUG-138 (135a817 before 9244471).
- The batch has no migration, secret or debug code.
- No kit, rule, agent-configuration, `.github/` or `release.config` file changed, and the `Full tests on:` line is untouched. One check script changed (finding 1).
- The bugs filed in this batch (BUG-112 to BUG-139) are rated within the defect guide. The diff does not add "Re-rate every open bug."

Findings: 3 founder, 0 fix, 3 set aside.

Test-change rulings (all upheld)

- c2f52e4, 17dde98, 102b676 and 154dbb3 are valid. Each repairs a test that could not run, load or pass lint, and no assertion changed.
- 0d2e31f, 0fb0658, 5fb48f1, 1f8828b, d8ef619, 5970846, 26c5430 and 135a817 are valid. They only add lines, and nothing skips, returns early or deselects a test.
- d610561 is valid. STR-22 allows photo changes on a published listing, and only a special case for the test's auction-less row passes the old check.
- a41598e and 79fa6b3 are valid. Each follows a founder decision quoted in `docs/prd.md`.
- 70d9597 is valid on the story's sentence "Anyone who watches or bid on a lot gets an ending-soon email once". Its "No check is removed" does not hold: the check that a first bid in the last hour gets no email is gone (finding 3).
- 168de93 was put back by 470bfbb and needs no ruling.

Founder findings

1. BUG-138. `checks/lint:15-17`.
   - Problem: a check script changed. `pip-audit` now skips CVE-2026-137940.
   - Label: founder. Every check-script change is a founder finding. This one is exactly the Option A quoted in `docs/prd.md`, and it skips nothing else.
   - Severity: low
   - Category: deploy

2. BUG-138. `rules/fastapi.md:61`, `docs/spec.md:368`.
   - Problem: both still say plain `uv run pip-audit`, "failing on any package with a known vulnerability". The script no longer does that, so the scan behind REQ-16 AC3 will not report this advisory while the skip stays.
   - Label: founder. Only the founder approves a rule-file change.
   - Recommendation: add the exception, naming BUG-139, to both through planning.
   - Severity: low
   - Category: prd

3. STR-41. `api/app/notify/due.py:37`, `api/tests/notify/test_bidding_emails.py:240-256`.
   - Problem: a person whose first bid or watch comes in the last hour gets "ends within 1 hour", even seconds before the close. With STR-27, every new bidder in an extended close gets one. No test covers it either way.
   - This was a founder finding in STR-41's review and in both earlier batch reviews. `docs/prd.md` still records no answer.
   - Label: founder. It decides who gets an email.
   - Recommendation: keep sending, and add a test that a first bid in the last hour gets exactly one email.
   - Severity: low
   - Category: prd

Set aside

4. STR-29 without STR-30 and STR-31. `web/components/lot-dialog/lot-dialog.tsx:55,89`, `web/lib/live.ts:122-127`.
   - Problem: prices now move live, but the viewer's own standing does not. A passed leader reads "You're winning" beside a price above their maximum. After a dropped connection, pages stop updating with no notice.
   - Label: set aside. STR-29's story puts both out of scope, and STR-30 and STR-31 own them. I recommend the founder not say release before both merge.
   - Workaround: reload the page.
   - Severity: medium
   - Category: core-flow

5. BUG-111, BUG-124 and BUG-136 together. `web/e2e/search.spec.ts:147`, `profile.spec.ts:142`, `live.spec.ts:124`.
   - Problem: three tests fail at random, and `web/playwright.config.ts` sets no retries, so any one of them fails `checks/test`.
   - Label: set aside. Each is filed, a rerun passes, and BUG-111's cause is in `main`. I recommend fixing BUG-111 and BUG-136 first in the next batch.
   - Workaround: rerun.
   - Severity: medium
   - Category: test

6. BUG-139. `api/tests/test_scripts.py:114-119`, `stories/BUG-139.md`.
   - Problem: the locked test requires the skip. BUG-139's Fix does not say the test must change with a `Test-change: STR-0`.
   - Label: set aside. This is intended, and the failing test will tell the builder. A line in BUG-139 would help.
   - Severity: low
   - Category: test

Open bugs from this batch that I rechecked and that stand as filed: BUG-113 to BUG-117, BUG-119 to BUG-132, BUG-136, BUG-137 and BUG-139.

Earlier set-aside findings I rechecked against the whole batch, which still do no harm together:

- Second batch review 3 and 6: the listener retries only `OperationalError`, and six test repairs followed tests-first commits.
- STR-22 review 3, 4, 5 and 7.
- STR-26 review 4 and 5.
- STR-27 second review 2.
- STR-29 review 4 and 6.
- STR-41 review 3.
