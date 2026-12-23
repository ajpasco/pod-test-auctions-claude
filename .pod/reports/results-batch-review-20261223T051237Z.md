role: batch-review
story: results
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-23T05:12:38Z
finished: 2026-12-23T05:19:02Z
exit: 0
tokens: input=36 cached=2788576 cache_write=265713 output=36983
turns: 63
cost_usd: 6.29
verdict: pass
commits:
tests:
screenshots:
---
First batch review of `results` (STR-42, STR-39, STR-33, STR-23). I read the whole diff, the trusted stories, rules, PRD and mockup, and each story's review and QA reports. I ran nothing: this role is read-only, and the merged batch has no CI or batch QA report yet.

- **Verdict:** pass. No critical or high `fix` finding, and no invalid locked-test change.
- **Findings:** two new low `fix` findings for the backlog (1, 2), no `founder` finding, six set aside (3 to 8). None was fixed here.
- **Tests first:** each `Tests:` commit comes before its code: 0db93cb before 9dbbeb1, a87f490 before 8749f89, 5743593 before 6142247, fded3ec before a760780. In STR-23's second round, each test change comes before its code, and the put-back 57a129c comes before its real code, 8f74ee8.
- **Protected files:** no kit, rule, agent-configuration, `.github/`, `release.config`, `pod.config`, check-script or `docs/` change, and no migration.
- **Access:** My bids reads only the caller's own bidder rows. `cancel_own` filters on the seller. Only the seller's email holds the fee and amount owed. Live and cancelled log files hold no maximum or salt.
- **Lost emails:** a bidder row is written only with an accepted bid (`api/app/auctions/bidding.py:100-103`), so only real bidders get one.

Test changes

All five ruled valid hold up against the diff.

- test-change: cc36e4a valid. Only the order of reads changes; `log_of` expires the session before the old reads.
- test-change: 317acfa valid. Additions only, and nothing skips, returns early or deselects. The fixture's draft listing answers 404 for its log, so no correct code passes the old tests.
- test-change: 4b57053 valid. Two assertions move from the ended message to REQ-4 AC3's "This auction was cancelled."; status, row and log checks are unchanged. The founder chose this wording on 2026-12-20 (prd.md:152-156), so there was nothing left to hand back as blocked.
- test-change: a532e4b valid. The cancelled case keeps its setup, bid, 409 and no-row-changed check in its own test (`api/tests/auctions/test_bidding.py:479-492`); sold and unsold are only renamed.
- test-change: 17a594c and f4fd5ca valid. Each adds one test at the end of the file, with nothing that skips.
- bf1d330 was ruled invalid and put back by 57a129c. The final file has the original check (`web/e2e/cancel-listing.spec.ts:107`), and `lot-dialog.tsx:66` is the real code.

Findings

1. Stories: STR-23 with STR-24 and STR-30. Files: `web/components/lot-dialog/lot-dialog.tsx:96-99`, `web/components/bid-form/bid-form.tsx:87-107`.
   Problem: a lot page open when its seller cancels keeps the bid form.
   - The live message turns the tag to Cancelled and shows the log inline, but `BidPanel` gets the lot as loaded, and nothing reads the page again. `ClosedTerms` refreshes only for sold and unsold.
   - Confirming a bid then gets 409 `auction_cancelled`, which has no branch of its own, so the review stays open with Confirm bid still offered.
   - No test cancels a lot with its page open. STR-23's second review set the form half aside as finding 7, and no bug was filed.
   Label: fix. Reason: wrong behaviour that follows from the code whenever a page is open at the cancel; the bid itself is correctly refused. STR-48 widens it to lots with bidders.
   Suggested fix: refresh when the live status becomes cancelled, give `auction_cancelled` the ended step's "Back to lot", and add a browser test. Fix it with BUG-143, BUG-150, BUG-152 and BUG-157, which share the cause.
   Likely: 85%
   Severity: low
   Category: core-flow
   Workaround: reload the lot, which says "This auction was cancelled." with no form.

2. Story: STR-33, with BUG-86. Files: `api/app/log/checks.py:34-45, 77-80, 83-88, 252-256`.
   Problem: rule 26 is bent again in the way BUG-86 records. Three handlers catch nine named errors, including `TypeError`, `AttributeError` and `KeyError`, and carry on with a value; none re-raises, returns an error response or reports to Sentry. STR-33's review listed rule 26 as followed.
   Label: fix. Reason: a broken rule by its letter and by BUG-86's precedent. A coding slip inside the checks would read as "check failed" with no report. It fails safe, so the harm is small.
   Suggested fix: add `checks.py` to BUG-86, whose question for the founder (may a handler turn a named, expected error into a defined value?) settles it. Narrowing the list to `_Spoiled`, `KeyError` and `IndexError`, with type guards, would also do. BUG-86's title now describes only its fixed half.
   Likely: 75%
   Severity: low
   Category: prd

3. Story: STR-23. File: `api/app/routers/listings.py:55-57`.
   Problem: carried from the first review, finding 5. Cancel lacks `require_not_suspended`, which Save has at :39.
   Label: set aside. Reason: nobody can be suspended until STR-49, and a listing with no bids affects no bidder. No bug holds it, and STR-49's row "bids, sells and rates" does not name cancelling; add it there.
   Severity: low
   Category: prd

4. Story: STR-39, with BUG-93. Files: `api/app/auctions/my_bids.py:75-81`, `api/app/schemas/my_bids.py:14`.
   Problem: My bids is a new copy of BUG-93's weak spot. `photos.first_of` can leave a listing out, and `MyBidOut.photo` is required, so the page would answer 500 for that bidder.
   Label: set aside. Reason: photos are locked from the first bid, so it needs a listing left with no ready photo just before that bid. Under 30% likely. Add My bids to BUG-93.
   Severity: low
   Category: core-flow
   Workaround: none needed while every published lot has a ready photo.

5. Stories: STR-33 with STR-27. Files: `api/app/log/checks.py:217, 224`, `web/lib/verify/checks.ts:203, 210`, `api/app/auctions/extension.py:16-20`.
   Problem: STR-33's review finding 4 has a second case. A bid placed within one millisecond of exactly two minutes before the end is logged with an extension equal to the old end in whole milliseconds, and `moved <= end` fails "No bids after the end" on an honest auction.
   Label: set aside. Reason: both windows are under a millisecond, so far below 30%. Compare the extension with `<` when STR-35 reuses these files.
   Severity: low
   Category: core-flow
   Workaround: none; the log itself is right.

6. Stories: STR-33 and STR-39 with STR-23. Files: `web/e2e/verify-result.spec.ts:35-61`, `api/tests/auctions/test_my_bids.py:70-74`, `api/tests/notify/test_close_emails.py:275-279`.
   Problem: three tests cancel an auction by hand because they were built beside STR-23. The browser one writes its own cancelled entry, without `by`.
   Label: set aside. Reason: the copies agree today. Call `cancelling.cancel` with a reason when STR-48 touches them.
   Severity: low
   Category: test

7. Stories: STR-33, STR-23. Files: `api/app/log/checks.py:24`, `web/components/listing-form/edit-listing.tsx:230`, `web/components/cancel-listing/cancel-listing.tsx:78-105`.
   Problem: small bends that do not add up. The two-minute window is restated outside `app/auctions/`. The edit page decides on status where My listings uses the API's `can_change`. The refusal dialog repeats the edit page's.
   Label: set aside. Reason: the API refuses in every case, and the values agree.
   Severity: low
   Category: prd

8. Story: STR-23. File: `web/e2e/cancel-listing.spec.ts`.
   Problem: the put-back also restored double quotes and semicolons, unlike the other specs. The first review's two extra checks, no Review bid button and no Your maximum field, were never added back.
   Label: set aside. Reason: `npm run lint` is ESLint only, so nothing fails, and the original check is the stricter one.
   Severity: low
   Category: test

Open bugs

- BUG-160 to BUG-167 are rated within `guides/defects.md`; none needs a new rating.
  - BUG-164 stays medium with its workaround: the check against the closed entry is real, and only the comparison with the auction's own record cannot fail. STR-34's row "The recorded winner is changed but the log is not" needs it fixed first.
  - BUG-165 stays low: neither report cites both the app's and the mockup's screenshot. It and BUG-166 are mockup differences for the founder at the batch stop.
  - BUG-161 stays low: rule 8 is bent in one place, and the sweep sends within a minute.
- QA treats the same thing two ways: STR-33's files the extra close button as BUG-166, and STR-23's calls it "not a defect" on "Cancel this listing?". One founder answer should cover both.
- BUG-86 stays open without `Status: fixed`.
