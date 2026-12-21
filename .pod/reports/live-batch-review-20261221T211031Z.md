role: batch-review
story: live
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-21T21:10:32Z
finished: 2026-12-21T21:21:03Z
exit: 0
tokens: input=46 cached=3940627 cache_write=346200 output=59114
turns: 83
cost_usd: 8.69
verdict: pass
commits:
tests:
screenshots:
---
Pass, with two founder findings to settle at the batch stop; finding 1 is rated critical and should be answered before the merge.

I read the whole diff (STR-20, STR-22, STR-26, STR-27, STR-29, STR-41 and BUG-112), the trusted stories, rules, PRD and mockup, and every review and QA report for these stories. I ran nothing: this role is read-only.

- No critical or high `fix` finding, and no invalid locked-test change.
- Every `Tests:` commit comes before its story's code. The one invalid test change (168de93) was put back by 470bfbb.
- No kit, rule, agent-configuration, `.github/`, `release.config` or check-script file changed, and the `Full tests on:` line is untouched.
- The batch has no migration, secret or debug code.
- The three stories that changed `bidding.place` (STR-22, STR-27, STR-41) fit together: one lock, one transaction, extension before the NOTIFY, and the outbid row tied to the passed leader's own bid.
- The bugs filed in this batch (BUG-113 to BUG-128) are rated within the defect guide. The diff does not add "Re-rate every open bug."

Findings: 2 founder, 5 fix (1 medium, 4 low, for the backlog), 2 set aside.

Test-change rulings (all upheld)

- c2f52e4 (STR-27) valid. A rename so the shadowed test runs, and a rewrapped assert with the same meaning.
- 17dde98 (STR-22) valid. The test read an expired row after its own rollback.
- d610561 (STR-10's file, for STR-22) valid. The removed check refused a photo on a published listing, which STR-22's note now allows. Only a special case for the test's auction-less row passes it. STR-10 itself says nothing about published listings.
- 0d2e31f, 5fb48f1, 1f8828b (STR-22), 0fb0658 (STR-27) and d8ef619 (STR-29) valid. Additions only; nothing skips, returns early or deselects a test.
- a41598e (STR-46's files, for BUG-112) valid. It follows the founder's decision of 2026-12-21 quoted in `docs/prd.md`.
- 102b676 (STR-29) valid. Node could not load the file, and no assertion changed.
- 70d9597 (STR-41) valid. The story's "Anyone who watches or bid on a lot gets an ending-soon email once, when it has an hour or less left" supports it. Its `Why:` overstates "No check is removed": see finding 2.

Founder findings

1. STR-26. `api/app/listings/lot_view.py:147-160`, shown at `web/components/bid-review/bid-review.tsx:55`.
   - Problem: the leader's-raise warning gives the exact rise, which is the runner-up's maximum plus one increment, less the price. A leader held at their own maximum can work back to the runner-up's sealed maximum. QA reproduced it: "$4" reveals the $103.
   - The PRD privacy table gives a maximum to "Only the bidder until the close". The PRD's "Leader's raise" assumption asks only that the review "warns a leader in this position".
   - This is STR-26 review finding 1. No answer is recorded in `docs/prd.md`, and no story holds it.
   - Label: founder. The code does what the story's row and its locked test (`api/tests/listings/test_raise_warning.py:34`) say, so the clash is between the story and the PRD. The extra exposure is small: when the leader is not capped, the price rule already shows everyone the runner-up's maximum. I put real harm under 30%.
   - Recommendation: show a cap that does not depend on the rival, one increment at the current price. The mockup's `b-raise` ("as much as $10" at $620) fits this reading. The story's $4 row becomes $5, with a `Test-change:` that cites the decision.
   - Severity: critical
   - Category: security

2. STR-41. `api/app/notify/due.py:37-66`, `api/tests/notify/test_bidding_emails.py:240-256`.
   - Problem: a person whose first bid or watch comes in the last hour gets "ends within 1 hour", even seconds before the close. With STR-27, every new bidder in an extended close gets one.
   - Test change 70d9597 removed the only check of this case, so no test covers it either way.
   - This is STR-41 review finding 1, still open.
   - Label: founder. It decides who gets an email, and the story's sentence and its matrix row ("Only at 60, once") can be read both ways.
   - Recommendation: keep sending, as the story's sentence says, and add a test that a first bid in the last hour gets exactly one email.
   - Severity: low
   - Category: prd

Fix findings (backlog; none blocks)

3. STR-22, with STR-10. `api/app/listings/photos.py:153-165` and `:211-236`.
   - Problem: a published listing's photo can join the lot after the first bid. `add` holds the auction and refuses a listing with a bid, but the upload goes straight to storage for 10 minutes. `finish` and `check` never look at the auction, and the sweep checks any waiting photo.
   - Steps: ask for an upload address, let a bid arrive, then upload. The copies are made and `lot_view` shows the photo.
   - REQ-2 AC2 refuses an edit that arrives after the first bid. A seller can keep an address open on purpose. No test covers it.
   - Label: fix. The path is certain in the code, and it breaks a PRD rule.
   - Fix: in `photos.check`, take `scheduling.hold` for a published listing before saving the copies. When it refuses, delete the row and the files. Add a test.
   - Severity: medium
   - Category: prd

4. STR-22 with STR-29. `web/components/my-listings/my-listings.tsx:73`, `web/lib/live.ts` (`withLive`).
   - Problem: My listings now shows a first bid live ("1 bid"), but `can_change` stays as loaded, so **Edit** stays beside it. The edit page opens for a listing with bids (STR-22 review finding 4, set aside), and the save is refused.
   - Label: fix. It happens whenever a first bid arrives with the page open. Nothing wrong is saved.
   - Fix: hide **Edit** once the live bid count is above zero.
   - Workaround: reload the page.
   - Severity: low
   - Category: prd

5. STR-22 with STR-29. `api/app/auctions/scheduling.py:51-56`.
   - Problem: an edit that moves a Scheduled auction's price, start or end sends no NOTIFY, so open pages keep the old values. BUG-128 lists opening, closing, cancelling and admin removal, but not this write.
   - Label: fix. Certain, and the same class as BUG-128.
   - Fix: add it to BUG-128 and send the NOTIFY from `scheduling.schedule` when it changes an existing auction.
   - Workaround: reload the page.
   - Severity: low
   - Category: core-flow

6. STR-27 and STR-41. Rules repeated outside their home.
   - `web/components/bid-receipt/bid-receipt.tsx:13,53` works out the server's time from the 2-minute extension rule (Next.js rule 6; STR-27's second review set it aside).
   - `api/app/notify/due.py:18` defines the "ending soon" hour again, beside `api/app/listings/browse.py:18`.
   - `api/app/notify/messages/outbid.py:19` repeats the time format of `messages/invite.py:27`.
   - With BUG-116 (`raise_may_add` outside `app/auctions/`), four rule copies arrived in one batch.
   - Label: fix. The first is a certain rule breach; the others are duplicates that can drift.
   - Fix: have the receipt take the server's time from the API, and share one constant and one formatter.
   - Severity: low
   - Category: prd

7. Planning commits 8e64e85 and 09e6ad8. `README.md:63`, `docs/prd.md:296`.
   - Problem: the README still says sample ratings have "both sides rating each other". JRN-12 step 1 still lists "unpaid orders" on a profile. Both contradict this batch's founder decisions. BUG-123 covers only the README's unpaid count.
   - Label: fix. Certain; the text is wrong.
   - Severity: low
   - Category: prd

Set aside

8. STR-29. `api/app/live/listener.py:36-52`.
   - Problem: only `OperationalError` is retried. Any other error ends the listener task with no log and no alert, and the health check stays green. The page has no reconnect until STR-31. No bug holds this (STR-29 review finding 5).
   - Label: set aside. It needs an unexpected error type, well under 70% likely. Recommend STR-31 log and retry every error here.
   - Workaround: restart the API copy.
   - Severity: medium
   - Category: core-flow

9. Batch-wide. `web/e2e/bid-refused.spec.ts`, `edit-listing.spec.ts`, `extension.spec.ts`, `featured.spec.ts`, `live.spec.ts`.
   - Problem: five more copies of the `sql` and `checkScreens` helpers.
   - Label: set aside. BUG-109 already holds this; add these files to it.
   - Severity: low
   - Category: test

Earlier set-aside findings I rechecked against the whole batch, which still do no harm together:

- STR-22 review 3: the auction lock is held during photo deletes.
- STR-26 review 4 and 5: the moved-price message, and the token kept through **Edit bid**.
- STR-27 review 2 and 3: the clock test, and lots with no opened entry.
- STR-29 review 3, 4 and 6: the form keeps the loaded lot until STR-30, a brief stale state, and where the models sit.
- STR-41 review 3: a queued ending-soon send at the close.
