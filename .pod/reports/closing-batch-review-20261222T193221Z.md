role: batch-review
story: closing
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-22T19:32:23Z
finished: 2026-12-22T19:42:20Z
exit: 0
tokens: input=38 cached=3146491 cache_write=310529 output=56850
turns: 74
cost_usd: 7.87
verdict: pass
commits:
tests:
screenshots:
---
I read the whole batch diff (STR-30, STR-38, STR-17, STR-32), the trusted stories, rules, PRD and mockup, and each story's review and QA reports. I ran nothing: this role is read-only.

- **Verdict:** pass. No critical or high `fix` finding, and no invalid locked-test change.
- **Tests first:** each `Tests:` commit comes before its story's code (05dfc97, 52663ed, c3bf191, ff865ba).
- **Test changes:** all 16 hold up against the diff. These are cb8d3d6, 4e48240, 3c4abe4, 6ac0c19, 2fcc8e2, 9feb021, 28ad6c4, edad049, 216e697, 293f38b and 92c0032, plus six that only add tests.
- **Protected files:** no kit, rule, agent-configuration, `.github/`, `release.config` or check-script change, and `Full tests on:` is untouched. `docs/prd.md` and `stories/STR-38.md` gain only the founder's recorded answer of 2026-12-22.
- **Data:** migration 0003 is new, has a working downgrade, and is safe to deploy and roll back.
- **Bug ratings:** BUG-141 to BUG-149 match `guides/defects.md`.
- **Findings:** one new medium `fix` for the backlog (finding 1), two `founder` findings carried from the story reviews (2 and 3), and eight set aside. None was fixed here.

Findings

1. Stories: STR-30 with STR-32. Files: `web/components/bid-panel/bid-panel.tsx:26`, `web/components/lot-dialog/lot-dialog.tsx:60`, `web/components/live-provider/live-provider.tsx:124-127`.
   Problem: at the close, a bidder can see "You're winning" on a lot they have just lost.
   - The close sends every bidder the public message, which drops their live standing.
   - `BidStanding` is given the lot as loaded, still "live" until `router.refresh` lands, so it falls back to the standing from page load.
   - Failure case: Priya opens the lot while leading, Theo outbids her, and she stays on the page to the end. At the close the page shows Sold, "Winning price" and "You're winning" until the refresh lands. If the refresh fails, it stays.
   - The STR-30 reviews set this fallback aside as needing a sign-out in another tab. STR-32 makes it happen at every close.
   - No test covers it: the loser in `close.spec.ts` loads the page already outbid.
   Label: fix. Reason: wrong status at the moment that matters most, and certain from the code in that case.
   Suggested fix: show leading or outbid only while the lot's live status is "live", and never fall back to the loaded standing once the connection has spoken for that lot. Add a browser test for the case above.
   Severity: medium
   Category: core-flow
   Workaround: reload the lot.

2. Story: STR-30. File: `api/app/live/viewers.py:22` and `:138-145`.
   Problem: carried from the STR-30 reviews, still open. A page keeps getting its standing for up to 2 seconds after its session ends. New here: `_recheck` survives only database errors, so any other error ends the loop and the standing stays on until the page closes.
   Label: founder. Reason: about sign-in, so never set aside; far below 30% likely to expose anything. The founder decides whether 2 seconds is acceptable. I recommend also making the loop drop the standing whenever it exits.
   Severity: critical
   Category: security

3. Story: STR-38. File: `web/components/watch-heart/watch-store.ts:106`.
   Problem: carried from the STR-38 reviews, still open. A page drawn for a visitor can send a heart change as an account signed in in another tab, and keeps it under the visitor key. Findings 2 and 3 share a cause: STR-30 tracks the signed-in person by the layout's CSRF token and STR-38 by the header's account id plus its own session read. Together they expose nothing new.
   Label: founder. Reason: another account's data, below 30%. Suggested fix from the review: `owner !== undefined && found.account_id !== owner`; one shared source would close both.
   Severity: critical
   Category: security

4. Stories: STR-30, STR-38, STR-17. Files: `web/components/outbid-notice/outbid-notice.module.css:72-76`, `web/components/lot-dialog/lot-dialog.module.css:103-121`, `web/components/lot-photos/lot-photos.module.css:72-81`, `web/components/photo-zoom/photo-zoom.module.css:20-22`.
   Problem: three stories each take height from the lot dialog on a short phone, and no test combines them.
   - The outbid notice moves the dialog down and shortens it, while the photo limits from BUG-1 and the zoom view still assume 90% of the screen.
   - A failed watch adds a line (BUG-144).
   - The short-photo button row is the one that overlaps at 360 wide (BUG-147).
   - An outbid bidder at 390×700 may have to scroll to reach Review bid.
   Label: set aside. Reason: not run here, the mockup draws the notice above the dialog, and the content scrolls; below 70%. QA check: at 390×700 as Priya, outbid on the open lot, is Review bid in view; and open Zoom with two notices showing.
   Severity: medium
   Category: visual

5. Story: STR-32. Files: `api/app/seed/sample.py:13`, `api/app/seed/closed.py`, `README.md`.
   Problem: carried from the STR-32 review, finding 4. `bin/sample-data` fails with TooManyBids on a database loaded before this batch, while the README still says loading again adds no lots.
   Label: set aside. Reason: local databases only, and the transaction rolls back. A demo needs a new `POD_DATABASE`.
   Severity: low
   Category: core-flow
   Workaround: load into a new database, as the README says.

6. Story: STR-32. File: `api/app/seed/closed.py:26`.
   Problem: carried from the STR-32 review, finding 3. The Technics order's 48-hour deadline is a day past when the data loads. STR-45's sweep will turn it Unpaid at once, so the sample pay journey cannot be walked.
   Label: set aside. Reason: nothing changes until STR-43 and STR-45; fix it there by closing the sale under 48 hours before loading.
   Severity: low
   Category: prd

7. Story: STR-30. File: `web/e2e/outbid.spec.ts`.
   Problem: the story's note "The ticket is never in an address" has no automated check. QA checked it by hand.
   Label: set aside. Reason: `liveAddress` takes no ticket, so a breach is far below 70%.
   Severity: low
   Category: test

8. Stories: STR-30 with STR-32. Files: `web/components/closed-result/closed-result.tsx:47`, `web/components/bid-panel/bid-panel.tsx:27-28`.
   Problem: "That’s you" uses the mockup's curly apostrophe, while the standing messages use the PRD's straight one, which 4e48240 ruled the app's style.
   Label: set aside. Reason: taste; each follows its own source.
   Severity: low
   Category: visual

9. Stories: STR-30, STR-32. Files: `web/components/lot-dialog/lot-dialog.tsx:58-59`, `README.md:65`, `web/components/bid-panel/bid-panel.tsx:63`, `api/app/log/public_log.py:88`.
   Problem: comments and one README sentence still say STR-30 or STR-32 is to come.
   Label: set aside. Reason: words only.
   Severity: low
   Category: core-flow

10. Stories: all four. Files: `web/e2e/close.spec.ts`, `outbid.spec.ts`, `photos.spec.ts`, `watchlist.spec.ts`.
    Problem: each spec has its own copy of the `sql`, `open` and `checkScreens` helpers.
    Label: set aside. Reason: the older specs do the same, and nothing is wrong.
    Severity: low
    Category: test

11. Story: STR-30. Files: `api/app/live/viewers.py:138-145`, `api/app/live/tickets.py:32-47`.
    Problem: carried set-asides. Every signed-in page reads the database every 2 seconds, and `live_tickets` rows go only when their session does.
    Label: set aside. Reason: STR-32 adds no load to either; STR-55's load test should use signed-in watchers.
    Severity: medium
    Category: core-flow
