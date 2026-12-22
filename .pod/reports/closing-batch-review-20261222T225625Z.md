role: batch-review
story: closing
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-22T22:56:26Z
finished: 2026-12-22T23:06:11Z
exit: 0
tokens: input=52 cached=4745017 cache_write=345258 output=55153
turns: 70
cost_usd: 8.68
verdict: pass
commits:
tests:
screenshots:
---
Second batch review of `closing` (STR-30, STR-38, STR-17, STR-32, then BUG-153 and BUG-154). I read the whole diff, the trusted stories, rules, PRD and mockup, and each story's latest review and QA reports. I ran nothing: this role is read-only.

- **Verdict:** pass. No critical or high `fix` finding, and no invalid locked-test change.
- **Since the first batch review:** its founder findings 2 and 3 are fixed as BUG-153 and BUG-154, and I found no fault in either fix. Its finding 1 is filed as BUG-150.
- **Findings:** one new low `fix` for the backlog (1), one `founder` finding (2), eight set aside (3 to 10). None was fixed here.
- **Tests first:** each `Tests:` commit comes before its code: 05dfc97, 52663ed, ff865ba, c3bf191, 3657aa4, 1e22b6a, and 568a25d before 5a1dc83.
- **Protected files:** no kit, rule, agent-configuration, `.github/`, `release.config`, `pod.config` or check-script change. `Full tests on: GitHub` is untouched. `docs/prd.md` and `stories/STR-38.md` gain only the founder's recorded answers.
- **Data:** migration 0003 adds a nullable column, an index and a cascading foreign key, and has a working downgrade. No story's `Files:` names it; STR-30's second round needed it.

Test changes

All 20 hold up against the diff.

- test-change: cb8d3d6 valid. Only bid amounts and one bidder change; the old amounts were below maximums already placed, which REQ-3 AC5 refuses.
- test-change: 4e48240 valid. REQ-5 AC1 writes straight apostrophes. The notice is a second status inside the dialog, and the seller's check still requires at least one lot 1308 message.
- test-change: 3c4abe4 valid. Next.js's route announcer is also an alert, and the card scope is narrower.
- test-change: 6ac0c19 valid. REQ-6 AC7 puts a heart on the banner; the arrows must still be absent.
- test-change: 2fcc8e2 valid. The setup's outbid email logs "a job was not queued" at error level (`api/app/tasks.py:101-104`), so correct code fails the old count. The loop must still log exactly one error.
- test-change: 9feb021 valid. Counts stay exact, and `test_closing.py` checks the two closed lots.
- test-change: 28ad6c4 valid. Bidder 4 needs a fifth account because Theo is the seller.
- test-change: edad049 valid. Only an unused argument goes.
- test-change: 216e697 valid. The list stays exact and in order.
- test-change: 293f38b valid. The exact "Sold" match is stricter than before.
- test-change: 92c0032 valid. It rates only the test's own order; no check changes.
- test-change: 1488725, e0feb6d, fdab768, 3ed67b8, 3f31c23, 0c71860, 3657aa4, 1e22b6a, 568a25d valid. Each only adds tests and imports, and nothing added skips, returns early or deselects a test.

Findings

1. Stories: STR-30 with STR-32. Files: `api/app/live/viewers.py:115-116`, `api/app/live/hub.py:134-135`, `own_auctions` in `api/app/live/state.py`, `LiveLots.own` in `web/components/live-provider/live-provider.tsx`.
   Problem: an outbid notice can stay on screen after its lot has closed.
   - A signed-in page follows the lots its person bid on, even when it does not show them. `own_auctions` returns live lots only.
   - The close's message goes out 200 ms after the close. If the 2-second recheck runs in that gap, it drops the closed lot from the page's followed lots first, and the sender then skips the page.
   - The page never hears that the lot is over, so the notice stays and **View lot** opens a sold lot. This is about one close in ten for such a page.
   - A page that shows the lot is not affected.
   Label: fix. Reason: wrong behaviour that follows from the code in that window; no test closes a lot the page does not show.
   Suggested fix: in `recheck`, also send the lots that left (`after ^ before` in place of `after - before`), and add an API test that closes such a lot during a recheck.
   Severity: low
   Category: core-flow
   Workaround: select Close on the notice.

2. Stories: BUG-153, STR-30. File: `api/tests/live/test_own_status.py`.
   Problem: no automated test shows that ending one session leaves the same account's page in another session with its standing. BUG-153's review set this aside.
   Label: founder. Reason: it is about sign-in, so it is never set aside. Harm is far below 30% likely: every wake-up checks the page's own session hash (`api/app/live/tickets.py`, `_session_lasts`), and BUG-153's QA saw the other session keep its standing. I recommend adding the test with BUG-157's fix.
   Severity: low
   Category: test

3. Story: BUG-153. Commits: 1e22b6a, 568a25d.
   Problem: two commits carry `Tests: BUG-153`, and the second comes after the first code commit, f995117.
   Label: set aside. Reason: each round's tests come before that round's code, and both only add lines.
   Severity: low
   Category: test

4. Story: STR-30. Files: `api/app/live/viewers.py:157-167`, `api/app/live/tickets.py`.
   Problem: carried. Every signed-in page reads the database every 2 seconds, and `live_tickets` rows go only when their session does.
   Label: set aside. Reason: short indexed reads, unmeasured; STR-55's load test should use signed-in watchers.
   Severity: medium
   Category: core-flow
   Workaround: none needed at pilot scale.

5. Story: STR-32. Files: `api/app/log/public_log.py:88-90`, `web/components/bid-log/log-entry.tsx`.
   Problem: carried. A closed lot's log shows a bare "Revealed" entry and "Sealed" bids, and Save log has `winner` and `price` null.
   Label: set aside. Reason: STR-33 owns these files, and the closed entry carries the winner and price. Releasing before STR-33 would show this unfinished.
   Severity: medium
   Category: prd

6. Story: STR-32. Files: `api/app/seed/sample.py:13`, `api/app/seed/closed.py`.
   Problem: carried. `bin/sample-data` fails with TooManyBids on a database loaded before this batch, and the Technics order's deadline is already past when loaded.
   Label: set aside. Reason: the sample clock is refused outside local mode, the load rolls back, and nothing reads the deadline until STR-45.
   Severity: low
   Category: core-flow
   Workaround: load into a new `POD_DATABASE`.

7. Stories: STR-30, STR-32, STR-38. Files: `web/components/lot-dialog/lot-dialog.tsx:58-59`, `web/components/bid-panel/bid-panel.tsx:63`, `api/app/log/public_log.py:88`, `README.md`, `docs/spec.md:334`.
   Problem: comments and sentences are out of date. The README says the ending-soon email for watched lots "comes with STR-41", which is already built (`api/app/notify/due.py:47`). The spec says the listener hears `auction_events` only.
   Label: set aside. Reason: words only.
   Severity: low
   Category: prd

8. Stories: STR-30, STR-32, STR-38, STR-17. Files: the four new specs in `web/e2e/`, `web/components/closed-result/closed-result.tsx` (`Day`), `web/components/lot-dialog/lot-dialog.tsx:119-127`, `api/app/live/tickets.py`, `api/app/accounts/sessions.py:23-37`.
   Problem: the same logic is written twice in three places. The specs each copy `sql`, `open` and `checkScreens`; `Day` copies `Start`; and the session check is in both `_session_lasts` and `user_for`.
   Label: set aside. Reason: the copies agree today.
   Severity: low
   Category: test

9. Story: STR-30. File: `web/e2e/outbid.spec.ts`.
   Problem: carried. "The ticket is never in an address" has no automated check.
   Label: set aside. Reason: `liveAddress` takes no ticket, and QA checked it by hand.
   Severity: low
   Category: test

10. Story: BUG-153. File: `api/tests/live/test_own_status.py` (`test_a_session_ended_while_the_listener_is_down_stops_the_status_at_once`).
    Problem: carried. The test needs two commits and a query to finish within the patched 1.5-second retry wait, so a heavily loaded machine could fail it.
    Label: set aside. Reason: milliseconds under normal load, and test-only.
    Severity: low
    Category: test

Open bugs

- BUG-141 to BUG-157 are rated within `guides/defects.md`; none needs a new rating.
  - BUG-141 stays medium: mockup #b-outbid draws no header, so the notice covering the profile button is not an overlap the mockup draws apart.
  - BUG-147 stays medium: 360 wide is not a listed width.
  - BUG-157 stays core-flow: the standing it shows was loaded while the session was valid.
- BUG-143, BUG-150, BUG-152 and BUG-157 share one cause: `lot-dialog.tsx:60` and `:95` pass the lot as loaded, and `bid-panel.tsx:26` falls back to it. I recommend fixing them as one story.
