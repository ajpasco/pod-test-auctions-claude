role: batch-review
story: unpaid
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-25T06:10:14Z
finished: 2026-12-25T06:22:21Z
exit: 0
tokens: input=60 cached=4913225 cache_write=389404 output=58453
turns: 79
cost_usd: 10.12
verdict: pass
commits:
tests:
screenshots:
---
Batch review of batch "unpaid": STR-45 (orders go Unpaid after 48 hours), STR-51 (delete account), STR-47 (rate the seller), STR-36 (verify a bid by receipt), BUG-214 and BUG-242.

I reviewed from the diff file, the trusted stories, rules, PRD, spec and mockup, and each story's review, QA and CI reports. This role is read-only, so I ran no tests; every statement below comes from reading. I did not open the BUG-242 review and QA reports; the commit list records both as pass.

Verdict: pass. There is no critical or high `fix` finding and no invalid locked-test change. Two findings go to the founder, two low `fix` findings go to the backlog, and six are set aside.

Passed:
- Tests before code: every story's `Tests:` commit comes before its code. d3e530c before 9d50702 (BUG-242), 3db56ce before 1081a3e (BUG-214), 2576cd3 before 6c57b76 (STR-51), ef42e20 before 48b7e2d (STR-45), d9fb409 before cbc5d4b (STR-47), 70a9a81 before 996d380 (STR-36).
- Locked tests: all 13 test changes are valid (rulings below). c863c2c was put back exactly by e46d6bf and redone properly as 0c7d911.
- Cross-account access: none found. Receipts seal other bidders' maximums until the auction ends and list saved receipts only for the signed-in bidder. Only the order's buyer can rate. Deletion needs the person's own session, password and CSRF token. The shared "Deleted user" row cannot sign in and its profile answers 404.
- Data change: 0005_account_deletion is the only migration. It follows 0004 and has a working downgrade.
- Cross-story merges: `web/components/order/order.tsx` (STR-45 and STR-47) and `web/components/bid-receipt/bid-receipt.tsx` (BUG-214 and STR-36) fit together. Deletion racing a bid, an auction close or a payment ends safely by refusal or lock order. A queued email whose notification row was deleted is skipped.
- Kit and config: no kit, rule, agent-config, `.github/`, `release.config`, check-script, `Full tests on:` or `docs/spec.md` change. The diff does not add "Re-rate every open bug."
- Leftovers: no debug code, secrets or stray files.

Test-change rulings

test-change: 9d50702 valid. BUG-242 only adds to `api/tests/conftest.py`: it removes CLAUDECODE and CLAUDE_CODE_CHILD_SESSION from the test environment. No test is skipped, deselected or loosened.
test-change: 09aa430 valid. The seller's Unpaid order in `web/e2e/order.spec.ts` now expects the mockup's sentence and "Sell an item" (docs/mockup.html:706, `#s-order-unpaid`). The Paid checks are untouched.
test-change: 1d12063 valid. Only the helpers in `api/tests/payments/test_deadline.py` change, to read an order's ID without a lazy load. No assertion changes.
test-change: d8d6865 valid. Only the setups in `api/tests/accounts/test_deletion.py` change. Every old assertion is kept, and two checks and one test are added.
test-change: daaad86 valid. `web/e2e/settings.spec.ts` now counts five section headings under `main h2` instead of three, matching the new Delete account section. It is stricter.
test-change: bec4b4a valid. `web/e2e/delete-account.spec.ts` creates its own account (Rowan) instead of relying on sample data, and the sample account is removed again. No assertion is weakened.
test-change: 0c7d911 valid. The receipt dialog sits inside the lot dialog with no portal (`web/components/dialog/dialog.tsx`), so a strict single match could never pass. The test now requires exactly two visible matches.
test-change: ef45793 valid. The `sql` helper in `web/e2e/rate.spec.ts` never ran UPDATE statements because of a Python conditional. The fix makes the setup do what the test says. No assertion changes.
test-change: 70a9a81 valid. It only adds cases to `web/lib/verify/verify.test.ts` and `tools/verifier/verify.test.mjs` (STR-35 files) for receipt checks.
test-change: 4ae7e26 valid. The verifier's Unsold sentence now matches docs/prd.md:576 (REQ-10 AC9): "No bids, so there is no winner or price."
test-change: 943a59f valid. The old pattern `/"maximum|"salt/` in `web/e2e/verify-bid.spec.ts` failed on `"maximum_cents": null`, which the same story's API test requires for a sealed bid. The new pattern still fails on a shown maximum or salt. It is slightly looser for other key names, which the API tests cover.
test-change: 2fc495a valid. A Paid order has no photo in the mockup (`#b-paid`, docs/mockup.html:644), which BUG-172 fixes. The other three photo checks in `web/e2e/pay.spec.ts` are unchanged.
test-change: 66f8d19 valid. The scheduled row in `web/e2e/verify-result.spec.ts` goes from `[0,2,3,4]` to `[0,1,2,3,4]`. It is stricter.

Findings

1. An order can be marked Unpaid while its payment page is still open
Stories: STR-45
File: api/app/payments/settle.py:110-114, api/app/payments/deadline.py:23-32
Problem: When Stripe refuses to expire a session, `close_session` assumes the session stopped being open and reads it again. Nothing checks that the re-read session is no longer `open`. If it is still open, `record` answers `not_paid` and `close` marks the order Unpaid for good while the buyer can still pay on that page. A payment made afterwards is taken by Stripe but ignored, because the order no longer awaits payment. This breaks REQ-8 AC9 and the spec's Payments decision that the order is marked Unpaid only after the open session is expired and settled. No test covers a refused expire.
Label: founder
Reason: It is a payments finding and I put its chance at about 5%, below the 30% line: it needs Stripe to refuse the expire for some reason other than the session being closed. If it happens, a payment result is wrong, which the story's own instruction reserves for the founder. Suggested fix: mark Unpaid only when the returned session is expired or absent; if it is still open, raise PaymentsUnavailable so the next sweep tries again; add a stand-in test.
Severity: critical
Category: data

2. BUG-244 part (b) is rated low but describes a lost payment
Stories: STR-45 (BUG-216, BUG-244)
File: api/app/payments/settle.py:97-99, api/app/payments/checkout.py:42
Problem: Since BUG-216, any `resource_missing` answer from Stripe counts as "no session". If the Stripe key points at another account or mode, or a sandbox was replaced, an order whose session was really paid is marked Unpaid at the deadline, or gets a second payment page when the buyer presses Pay. BUG-244 files this with the unrelated lock-wait point (a) as low, core-flow, and records it as accepted by the stand-in (Opus 5.6, for the founder, msg_ba46d806760d). guides/defects.md says rarity changes severity only within its bounds, and a paid order that ends Unpaid is the data class.
Label: founder
Reason: Payments, and unlikely (under 30%) with payments in test mode. Commit d2849ce records that a stand-in acceptance is not Allan's own, so this needs the founder's own decision. Suggested: split (b) from (a); rate (b) critical, data; keep (a) low, core-flow. A cheap fix is to count a missing session as none only when the local stand-in is in use (`local_services_url` is set), and otherwise stop as before BUG-216.
Severity: critical
Category: data

3. A buyer can rate a seller who deleted their account
Stories: STR-47, STR-51
File: api/app/accounts/ratings.py:18-39, web/components/order/order.tsx:141-147
Problem: After the seller deletes their account, the buyer's Paid order still offers the rating form, titled for "Deleted user". The rating is saved against the shared "Deleted user" row and shown nowhere, while the form tells the buyer ratings are public. No test covers it.
Label: fix
Reason: It is wrong behaviour that happens every time a seller deletes after a paid sale and the buyer opens the order. The harm is small, so it goes to the backlog. Fix: show no form and refuse the request when the seller is deleted.
Severity: low
Category: prd

4. The buyer's Unpaid order shows a different sentence from the mockup
Stories: STR-45, STR-43
File: web/components/order/order.tsx:95-96, web/e2e/order.spec.ts:317, web/e2e/unpaid.spec.ts:165
Problem: The page says "This order can’t be paid now, and admins can see it." The mockup (`#b-unpaid`, docs/mockup.html:650) says "This order can’t be paid now. Admins can see how many orders an account left unpaid." The build copied the story's paraphrase (STR-45.md:8) instead of the mockup's text. Admins see a count, not the order. STR-45's review (finding 1) and QA (defect 1) both reported it, but no bug was filed for the sentence, and STR-45 added a second test that pins the paraphrase.
Label: fix
Reason: It is a certain mockup difference that fell out of tracking. The fix needs a `Test-change:` for both specs. The founder may instead choose to keep the wording at the batch stop.
Severity: low
Category: visual

5. A rating posted in the same instant as the buyer's own deletion keeps their old ID
Stories: STR-47, STR-51
File: api/app/accounts/ratings.py:18-39
Problem: `bidding.place` now locks the account row and refuses a deleted account. `rate` does neither. A rating that lands between deletion's unlinking and its commit keeps `ratings.rater_id` pointing at the deleted account, tied to an order and auction (REQ-15 AC3).
Label: set aside
Reason: Far below 70%: it needs the same person's two requests within milliseconds. Other writes, such as watches, have the same gap, and BUG-246 covers a related case. Worth one line in a backlog bug.
Severity: low
Category: prd

6. Cross-story paths have no automated test
Stories: STR-45, STR-47, STR-51
File: api/app/notify/messages/order_unpaid.py, api/app/payments/orders.py, api/tests/accounts/test_deletion.py
Problem: Three paths cross stories and no test runs them: an Unpaid sale whose seller then deletes and whose buyer opens the order; the unpaid email naming a deleted buyer; and deleting an account that wrote a rating through the real endpoint.
Label: set aside
Reason: By reading, the code handles all three. STR-51's Notes assign the first and third to batch QA.
Severity: low
Category: test

7. On sample data, a seller-to-buyer rating keeps a deleted buyer's old ID
Stories: STR-51 (BUG-248)
File: api/app/seed/ratings.py:41, api/app/accounts/profiles.py:68
Problem: Sample data includes ratings written by sellers about buyers. When such a buyer deletes their account, `ratings.rated_id` keeps their old ID. This is also the only case where migration 0005's downgrade could hit the `(order_id, rater_id)` key, when both sides rated and both deleted.
Label: set aside
Reason: The app cannot create these ratings, so only local sample data is affected. BUG-248's fix (dropping the sample seller-to-buyer ratings) covers it. Its low, prd rating holds.
Severity: low
Category: prd

8. BUG-111 stays medium for now
Stories: BUG-111
File: web/e2e/search.spec.ts:147
Problem: The test failed CI by chance once in this batch (PR #115, run 51701336813; the rerun passed after 57 minutes).
Label: set aside
Reason: guides/defects.md makes a test high, deploy once it has failed CI by chance more than once. One more failure reaches that. I recommend fixing it before the next batch.
Severity: medium
Category: test

9. BUG-218 was left open although its file was edited
Stories: STR-45 (BUG-218, BUG-238)
File: api/app/tasks.py:138-141
Problem: `settle_payment` still drops the jobs returned to it. BUG-218 was left open with the reason that `tasks.py` is outside the story's Files, yet 48b7e2d edits the same file to fix the same pattern for `close_unpaid_order`.
Label: set aside
Reason: The founder's order allowed dropping BUG-218 after BUG-238, and the bug stays tracked as low, prd. It is a two-line fix for the next story that touches payments.
Severity: low
Category: prd

10. Test helpers are copied into each new spec
Stories: STR-45, STR-47, STR-36, BUG-214
File: web/e2e/rate.spec.ts:15-24, web/e2e/unpaid.spec.ts:17-26, web/e2e/receipt-standing.spec.ts:27, web/e2e/verify-bid.spec.ts:19
Problem: Each new spec writes its own `python`, `sql` or `query` helper, as about thirty older specs do. One of the new copies had the bug that ef45793 fixed.
Label: set aside
Reason: Upkeep, not harm. One shared helper in `web/e2e/support/` would stop the copies drifting.
Severity: low
Category: test

Notes for the founder

- Two decisions are yours: findings 1 and 2. Both are unlikely, both end with a payment taken and the order Unpaid, and both have small fixes.
- BUG-243 (the delete-account password check has no limit on wrong tries; medium, prd) was also accepted by the stand-in. Its rating fits the guide, since the guesser must already hold the person's session, but it concerns sign-in credentials, so you may want to confirm it yourself.
- The other bugs filed in this batch are rated as the guide says: BUG-245, 246, 247, 248, 251 and 252 low; BUG-249 medium, core-flow with a workaround; BUG-250 medium, prd.
- Marked fixed in this batch: BUG-170, 172, 214, 216, 225, 227, 236, 238, 240 and 242. BUG-181 and BUG-237 are fixed in part. BUG-218 stays open.
- Five of the six stories needed a follow-up `Test-change` to repair the setup of tests they had just written (1d12063, d8d6865, ef45793, 943a59f, and c863c2c redone as 0c7d911). All are valid, but they show tests being committed before they could run.
- The severity instruction for review and QA still lives in each story's Notes rather than in `rules/project.md` or `pod.config`. The verify-pay batch review raised this as its finding 2.
- STR-36's review set aside its findings 5, 6 and 7 without bugs. Finding 7 is that the command-line verifier prints Pass for the seals of an empty sold file.
- Every story touched files outside its `Files:` line, each with a reason given: `api/app/tasks.py`; migration 0005, `bidding.py`, README and `settings.spec.ts`; README and `pay.spec.ts`; README, `verify-result.tsx` and `verify-result.spec.ts`.
- Batch QA still has to run the cases STR-51's Notes assign to it (finding 6).
