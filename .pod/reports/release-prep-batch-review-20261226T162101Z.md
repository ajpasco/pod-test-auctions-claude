role: batch-review
story: release-prep
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-26T16:21:02Z
finished: 2026-12-26T16:30:25Z
exit: 0
tokens: input=82 cached=5883757 cache_write=500706 output=43423
turns: 82
cost_usd: 11.43
verdict: pass
commits:
tests:
screenshots:
---
I read the whole diff file except the font's bytes: the test-change section, the commit list and the batch against main. I also read the PRD's founder's words, REQ-8 and REQ-14, the defects guide and the bug files this batch filed. Of the story reports, I read the BUG-256, STR-54 and BUG-292 reviews in full and only the verdict lines of the rest; every story ends with review pass and QA pass. This role is read-only, so I ran no tests.

There is no critical or high `fix` finding and no invalid locked-test change, so the verdict is pass.

- **Order:** every story's `Tests:` commit comes before its code.
- **Data:** migration 0007 is one additive table with a working downgrade.
- **Access:** I found no account reading or changing another's data.
- **Leftovers:** no secrets, debug code or skipped tests.
- **Protected files:** nothing changed in kit files, rules, agent configuration, `.github/`, `release.config`, `checks/` or the `Full tests on:` line.
- **Test changes:** each `Why:` and `To pass as written:` holds against the diff. Three rest on a stand-in's ruling (finding 1).

Findings: 1 `fix` (low), 5 `founder`, 5 set aside.

Findings

1. Decisions made for the founder by a stand-in
Stories: STR-75 (BUG-5, STR-49), BUG-292 (BUG-229), BUG-280 (STR-43, STR-45), BUG-119, BUG-297
File and line: the diff credits "Opus 5.6 for the founder" 70 times. The ones that change locked tests or the spec:
- diff:1469 (45f9856): emails become monospaced, which reverses BUG-5's fix.
- web/e2e/filters-dialog.spec.ts:34-62 and 90-104 (0b9db19), with docs/spec.md:372 (1150f1e): the Filters panel is no longer a modal dialog on phones, and the checks for modal, held focus and the Close button are removed.
- diff:1321 and :1370 (6bd9737, 5ab9bb6): the Unpaid tag loses its icon.
Problem: AGENTS.md says no agent approves. These rest on Allan's general answer of 2026-12-25 ("have the claude team fix the stuff"), not on an answer to each. The batch's own stories say earlier stand-in decisions do not stand. Three places credit the stand-in's rulings to "founder": the trailers at diff:1321, :1370 and :2566, and the comment at web/components/admin-accounts/admin-accounts.module.css:78.
Label: founder
Reason: the code matches the approved mockup, so each test change's Why line is true and I do not rule any invalid. Only Allan can confirm the three reversals. Recommendation: confirm all three, and correct the CSS comment.
Likely: 25%
Severity: medium
Category: prd

2. The BUG-76 launch check changes the host's database
Stories: STR-54, BUG-76, BUG-284, BUG-285
File and line: proof/access/on-host; proof/access/reset_timing.py:98-110, :141; docs/deploy.md:106
Problem: the check does four things to the host's database:
- It sets the database read-only for a time.
- It ends open connections.
- It leaves about 260 "Reset …" accounts behind.
- It needs the owner's DATABASE_URL on another computer.
A run that stops mid-fault leaves each API copy refusing writes until it is restarted (BUG-284 c). A stand-in approved running it this way.
Label: founder
Reason: it is a sign-in and secrets matter, so it cannot be set aside. It runs before launch, with no users. Recommendation: fix BUG-284 first, as its file already says, and add "restart the API copies" and "remove the copied URL" to the checklist item.
Likely: 20%
Severity: medium
Category: deploy

3. The stop check runs before the buyer check
Stories: BUG-256, STR-54
File and line: api/app/payments/checkout.py:34-35; api/app/payments/settle.py:194-195
Problem: while payments are stopped, any signed-in person who asks to pay or check any order ID gets 409 `payments_stopped`, not the 404 a non-buyer gets otherwise. The first such call in a process also asks Stripe for the account before the caller is known to own the order.
Label: founder
Reason: a payments finding under 30%. No order data is returned, and the stop is shown to every buyer anyway. Recommendation: call `buyers_order` first; it is a two-line swap with one test.
Likely: 5%
Severity: low
Category: core-flow

4. No written way back when the kept Stripe account is wrong or gone
Stories: BUG-256
File and line: api/app/payments/account.py (`ensure`); docs/deploy.md:107; migration 0007
Problem: the first account a payment path sees is kept for good. If that first key was the wrong one, or the sandbox is deleted, payments stay stopped until someone edits `stripe_accounts` by hand. docs/deploy.md does not say how, or that Allan decides. REQ-8 AC10's part about older payment pages is proven only against the stand-in until the launch check at docs/deploy.md:107 runs.
Label: founder
Reason: a payments finding under 30%. REQ-8 AC10 forbids changing the account, so the stop is as designed; the gap is the operator's instructions. Recommendation: add one paragraph to docs/deploy.md.
Likely: 15%
Severity: medium
Category: prd

5. The batch merges with before-release bugs open
Stories: BUG-76, BUG-277, BUG-284
File and line: stories/BUG-76.md:3-4; stories/BUG-277.md:21; stories/BUG-284.md:19
Problem: three before-release bugs are still open:
- BUG-76 (critical, security) waits for the host run.
- BUG-277 (high, deploy) waits by Allan's "low priority" answer.
- BUG-284 (medium, test) must be fixed before BUG-76's check counts.
Label: founder
Reason: none blocks this merge, and all three block the first release. BUG-277's own file says to show it to Allan again at this stop.
Likely: 100% open
Severity: high
Category: deploy

6. BUG-297 has no `Status: fixed` line
Stories: BUG-297
File and line: stories/BUG-297.md:3-4
Problem: its fix merged in this batch (c574319, then 65d2237), and guides/defects.md asks for `Status: fixed` when a fix merges. The file still reads as open.
Label: fix
Reason: a broken rule, for certain. The harm is a wrong open-bug count at the founder's stop. Backlog, one line.
Likely: 95%
Severity: low
Category: prd

7. BUG-297 and BUG-306 are in the wrong category
Stories: BUG-297, BUG-306
File and line: stories/BUG-297.md:4; stories/BUG-306.md:4
Problem: both are keyboard-focus defects under REQ-14 AC7. This batch re-rated the same kind of defect (BUG-211, BUG-293) as prd. The right lines for both are:
Severity: medium
Category: prd
Label: set aside
Reason: the severity does not change, so neither becomes critical or high.
Likely: 60%

8. The same text and helpers written several times
Stories: BUG-256, STR-73 to STR-78
File and line: web/components/order/pay.tsx:19 and api/app/payments/errors.py:57; web/e2e/admin-drawn.spec.ts:22, browse-drawn.spec.ts:76, forms-drawn.spec.ts:30, verify-drawn.spec.ts:24, order-drawn.spec.ts:30, payments-stopped.spec.ts:18
Problem: the stopped-payments sentence is written in the web app and in the API. The tests hold six copies of the same `sql`/`query` helper, two of `removeAsAdmin`, and two tests of the stopped order (order-drawn.spec.ts:293 and payments-stopped.spec.ts:65).
Label: set aside
Reason: nothing behaves wrongly today. The risk is that the two sentences drift apart; a shared helper in web/e2e/support/ is a backlog tidy.
Likely: 20%
Severity: low
Category: test

9. "Checking the result" has no control a touch user can close it with
Stories: STR-78 (BUG-166), STR-73
File and line: web/components/verify-result/verify-result.tsx:105
Problem: while the checks run, the modal has no button, and only Escape closes it. On a phone with a slow or stalled log request, the person waits or reloads.
Label: set aside
Reason: the mockup's v-checking draws it this way, and REQ-14 AC5 (Escape) holds. A failed request leads to the "Try again" screen, which has a close button.
Likely: 15%
Severity: low
Category: core-flow

10. The published proof results are not from the batch head
Stories: STR-54, BUG-256
File and line: proof/results/payments/20261226T004054Z-f067932.md; proof/results/access/20261226T022255Z-27ad8f4.md
Problem: both runs were made on story branches. Later commits in the batch changed the order screen and the tests; I did not check commit by commit whether any touched api/app/payments.
Label: set aside
Reason: the launch check runs at the launch commit anyway, and STR-54's review notes the same. Rerunning `proof/run` at the merge commit is cheap.
Likely: 10%
Severity: low
Category: test

11. Two small trailer and order slips
Stories: BUG-301, BUG-256
File and line: commit 9349a21 (web/e2e/cancel-listing.spec.ts:120); commit cc691f0 (api/local/stripe.py)
Problem: 9349a21 has `Test-change: STR-23` but no `Tests: BUG-301` trailer. cc691f0 changed the Stripe stand-in before BUG-256's `Tests:` commit 6cd6a75.
Label: set aside
Reason: both are test support only, and no app code came before its tests.
Likely: 90%
Severity: low
Category: test

Already filed by story reviews, and I agree with the ratings: BUG-273, BUG-274, BUG-275, BUG-276, BUG-278, BUG-283, BUG-285, BUG-286, BUG-287, BUG-298 and BUG-302. BUG-274 asks to put back the formatting of order.tsx and pay.tsx; STR-76 and STR-77 have since built on the reformatted files, so reverting now would add churn rather than remove it.
