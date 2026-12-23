role: batch-review
story: orders
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-23T12:08:03Z
finished: 2026-12-23T12:16:37Z
exit: 0
tokens: input=30 cached=2198189 cache_write=240947 output=47997
turns: 73
cost_usd: 6.21
verdict: pass
commits:
tests:
screenshots:
---
Verdict: pass. No critical or high `fix` finding, and all six locked-test changes are valid. I read the whole diff, the four stories (STR-31, STR-43, BUG-164, STR-34), both rule files, the PRD, the mockup and every review and QA report. I ran no tests: this role is read-only.

Checked, nothing found:
- Conflicts (check 1): none. STR-34's "recorded winner changed" row depends on BUG-164's fix, and both are in the batch.
- Data changes (check 4): no migrations. `bin/tamper` cannot be undone, is local only, and the README says so.
- Test order (check 9): every `Tests:` commit comes before its code (0aed37d, 23d46f8, 45503c2, c406d68).
- Protected files (check 12): no kit, rule, agent-config, `.github/`, `release.config`, `checks/` or `Full tests on:` change.
- Leftovers (check 7): no secrets or debug code.
- Access (check 6): `payments/orders.py` refuses everyone but the buyer and seller with one 404, and the buyer's schema has no fee fields.

Test changes
- test-change: fb48c3c valid. The two lot-link checks become order-link checks. The mockup's #m-won and #m-sold draw one button, so no correct email keeps `/lots/<n>`.
- test-change: 20c7c17 valid. `api/app/seed/bids.py:15-21` gives the hidden $129,000 on lot 1308 to a sample bidder, so Theo's bid could not move the price. No expectation changed.
- test-change: 38a308f valid. Same comparison, read by a select.
- test-change: de2b3c5 valid. The address is still checked and followed, and the admin still gets a 404.
- test-change: 45503c2 valid. Additions only; nothing skips, returns early or deselects.
- test-change: 71352dc valid. Only a helper's waits changed; every assertion is unchanged.

Findings

1. STR-42, STR-43. `api/app/notify/messages/won.py:32`, `sold.py:33`, `web/app/(account)/orders/[order]/page.tsx:30`, `web/components/sign-in-form/sign-in-form.tsx:34`.
Problem: the won and sold emails now open `/orders/<id>`, which needs a sign-in. A signed-out person is sent to `/sign-in`, and after signing in lands on `/`, not the order. Before this batch the button opened the public lot. JRN-5 step 2 says the winner opens the order from the email.
Label: fix (backlog). Reason: both redirects are plain in the code and no test covers the return.
Likely: 85%
Severity: low
Category: prd
Workaround: choose the email's button again after signing in, or My bids, then **Pay**.

2. STR-43. `api/app/auctions/my_bids.py:87`, `api/tests/auctions/test_my_bids.py:159`.
Problem: "only its buyer is given" the order ID, but no test asks My bids as a losing bidder on a sold lot. The only `order_id is None` check is on a live lot. The code is right today.
Label: fix (backlog). Reason: it guards one account from another's order, so it is not set aside. Add the losing-bidder assertion.
Likely: 90%
Severity: low
Category: test

3. STR-34 (BUG-175, confirmed). `web/components/verify-result/faults.ts:123-139` against `api/app/log/checks.py:210-228`.
Problem: `late()` accepts every extension, while the real check refuses one its bid does not justify. The same rules are written twice and already differ.
Label: fix (backlog, already BUG-175). Its rating holds.
Likely: 85%
Severity: medium
Category: prd
Workaround: the check list still shows which check failed.

4. STR-31, STR-43, STR-34 (BUG-176). `web/e2e/reconnect.spec.ts:99`, `order.spec.ts:119`, `verify-failed.spec.ts:117`.
Problem: each new spec copies its own `sql()` helper and `TRUNCATE users, rate_limits CASCADE` into `beforeEach`. That statement is the one that deadlocked in PR #87's CI. The batch adds 19 more runs of it; 31 spec files now hold a copy.
Label: set aside. Reason: I put the chance that BUG-176 should be high as "broken CI" at about 40%: it fails by chance and passes on rerun. Fix it once in `web/e2e/support/`. No report shows a green rerun of PR #87, so see a green test job on the batch pull request before merging.
Likely: 40%
Severity: medium
Category: test
Workaround: rerun the CI test job.

5. STR-31, STR-43. `End()` in `web/components/lot-dialog/lot-dialog.tsx`, `web/components/order/order.tsx:126-136`.
Problem: both split `formatTime`'s text on ", " and spaces to lay out day, hour and zone. With `closed-result.tsx` and `Start()` that makes four copies outside `lib/format.ts` (Next.js rule 12 in spirit).
Label: set aside. Reason: `formatTime` has a fixed shape today, so nothing shows wrong, and `bin/rules` passes.
Likely: 15%
Severity: low
Category: prd

6. STR-31 review finding 2, with STR-43. `web/lib/live.ts:210-218`.
Problem: a signed-in person with no bids who reconnects on a page with no lot stays "down", because no state arrives. The order page is one more such page. The next live lot they open shows "Reconnecting" until the follow reply.
Label: set aside. Reason: it lasts one round trip and corrects itself.
Likely: 75%
Severity: low
Category: visual

7. BUG-164 review finding 1, with STR-34. `api/app/log/public_log.py:75-98`.
Problem: a file saved in the instant of a close can fail `rules` falsely, and STR-34 would now mark the closed entry in red.
Label: set aside. Reason: a window of milliseconds; saving again clears it.
Likely: 5%
Severity: low
Category: core-flow

8. STR-43 (BUG-101). `api/app/seed/orders.py:7`, `api/app/seed/ratings.py:2`, `api/tests/auctions/test_my_bids.py:158`.
Problem: three comments still say STR-43 brings sample orders or the order link. The founder's 2026-12-21 decision made sample ratings wait for STR-43, which added no sample orders, so BUG-101 has no owner.
Label: set aside. Reason: no behaviour is wrong. Bring BUG-101's owner to the founder at this stop.
Likely: 90%
Severity: low
Category: prd

Open bugs (check 11): BUG-169 to BUG-176 are rated within `guides/defects.md`. The diff does not add "Re-rate every open bug."

For the founder at the batch stop:
- Mockup differences: BUG-170 (the seller's Unpaid order says "Owed to you $741") and BUG-172 (an extra photo).
- BUG-171 should land with or before STR-44.
- BUG-170 should land before STR-45, whose mockup screen the locked `order.spec.ts:320-324` contradicts.
