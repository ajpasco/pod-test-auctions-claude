# STR-82: Live updates carry the increment and a scheduled lot's new terms, and a late watch still gets its reminder
Requirements: REQ-3, REQ-5, REQ-2, REQ-7, REQ-23
Visible: yes
Product: yes
Files: api/app/live/state.py, api/app/schemas/live.py, api/app/auctions/scheduling.py, api/app/auctions/bidding.py, api/app/listings/watches.py, api/app/routers/watches.py, api/app/notify/due.py, web/lib/live.ts, web/components/live-provider/**, api/tests/live/test_live.py, web/tests/live.test.ts, api/tests/live/test_live_terms.py, api/tests/notify/test_late_watch.py, web/tests/live-terms.test.ts, web/e2e/live-terms.spec.ts
## What
- BUG-190 (audit item 4): each live message carries the increment at the lot's current price, from the agreed table (`api/app/auctions/increments.py`; `docs/prd.md` line 901), as the spec's live message says (`docs/spec.md`, "Live updates", "from phase 2, the increment at that price, BUG-190"). An open lot's "Bids rise by" shows it: a bid that moves a lot from $995 to $1,000 changes "Bids rise by $10." to "Bids rise by $25." within 1 second (REQ-5 AC1, REQ-3 AC2).
- BUG-128 (item 22): an edit that changes a Scheduled auction's starting price, start or length (`scheduling.schedule` on an existing auction) tells open pages in the same transaction, as opening already does (`api/app/auctions/opening.py:49-51`). Each live message carries the lot's start, so an open lot and its card show the new starting price, "Starts" time and end within 1 second, as [b-scheduled](../docs/mockup.html#b-scheduled) draws them, without a reload (REQ-5 AC1, REQ-2 AC2).
- BUG-192 (item 3): a person who first watches, or first bids on, a live lot that ends within the hour gets its ending-soon email and its notice at once, not only from the minute sweep, as the founder kept them ("A. Keep sending the ending-soon email", `docs/prd.md` lines 224-226; REQ-7 AC2, REQ-23 AC4). A watch 30 seconds before an unchanged close sends one email and one notice; a watch or bid that already has its row adds no second one, and the sweep still adds any row still waiting.
## Out of scope
The bid form, its review and the panel (STR-81), which read the live lot but are not changed here. `web/components/lot-dialog/lot-dialog.tsx` (STR-81): its "Bids rise by" and "Starts" already read the live lot from `useLive`, so it needs no change. Cards and other lists that use `withLive` (STR-83 owns admin listings and my bids, STR-85 the featured banner and profile): they keep working with lots that lack the new fields. BUG-140 (the ending-soon test gap), which the founder did not list, though this story's tests cover its watch case.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-3 AC2: a bid moves a lot from $995 to $1,000 while another person has it open | works | Within 1 second "Bids rise by $10." becomes "Bids rise by $25." (BUG-190) |
| REQ-5 AC1: the live message of a lot at $128,500 | works | It holds the increment at that price, $500, with price, bid count, status and end |
| REQ-5 AC1: a bid that stays inside one band | edge | The increment is unchanged and nothing else on the page moves |
| REQ-5 AC1: a message without the increment or start, as an older server copy sends | edge | The page keeps the increment and start it had; `withLive` still takes the lot |
| REQ-2 AC2: the seller moves a Scheduled lot's start and starting price while a bidder has it open | works | Within 1 second the open lot and its card show the new "Starts" time and starting price, with no reload (BUG-128) |
| REQ-2 AC2: the seller changes only a Scheduled lot's length | works | Open pages get one message with the new end |
| REQ-2 AC2: an edit refused after the first bid, or to a lot already Live | fails properly | "This auction has a bid, so it can't be changed." as now, and no message is sent |
| REQ-7 AC2: Priya first watches a live lot 30 seconds before an unchanged close | works | One ending-soon email to her, and one notice in her list (BUG-192) |
| REQ-23 AC4: the same watch with her ending-soon emails turned off | edge | No email, and the notice is still listed |
| REQ-7 AC2: a first bid in the lot's last minute | works | One ending-soon email and one notice to that bidder |
| REQ-7 AC2: a watch, then a bid, then the next sweep on the same lot | edge | Still one email and one notice |
| REQ-7 AC2: a watch on a lot ending in more than an hour | works | No row at once; the sweep adds it once the lot is within the hour, as now |
| REQ-7 AC2: a watch on a lot that has ended | fails properly | No email and no notice |
## Notes
Needs none.
Closes BUG-190, BUG-128 and BUG-192: each bug gets its own `Status: fixed` when this story merges (the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card)).
`api/tests/live/test_live.py` is locked by STR-29; change line 34 (the `FIELDS` set of the live message) and the `expected` and `same` helpers at lines 160-173, used at 171 and 380, with `Test-change: STR-29` and a `Why:` line: the message now has the increment and start.
`web/tests/live.test.ts` is locked by STR-29; change lines 75-106 only where a message or `withLive`'s result gains the new fields (line 105 compares `withLive`'s whole result) with `Test-change: STR-29` and a `Why:` line.
The live messages are not in `api/openapi.json`, so no generated type changes. `api/app/auctions/scheduling.py` is in this story alone; STR-88 calls `scheduling.hold` as it is and must not change it.
Opening's NOTIFY stays as it is (`api/app/auctions/opening.py`, not in Files); cancelling, removal and closing already send theirs.
Founder answer to review round 1's `ask` (2026-12-31 09:53 EST; Opus 5.6 for the founder, msg_3a4a99336013, under AGENTS.md's rule that the founder decides when a test and the PRD disagree): "Keep PRD line 901 as $995 to $1,000 and build a leader-raise test that hits $1,000 (do not change PRD line 901 — $995 to $1,000 is possible through a leader's raise)." So `docs/prd.md` line 901, BUG-190 and the first matrix row stay as they are. Add a test, additions only, in which a leader's raise moves an open lot from $995 to $1,000 under the "Leader's raise" assumption (`docs/prd.md` line 875). For example, a leader at $995 over a rival at $990 shows $995, and the leader raising to $1,200 makes it $1,000. Another person's open lot then changes "Bids rise by $10." to "Bids rise by $25." within 1 second. Keep the $995 to $1,005 tests. Do not change the price rule or the increments to reach $1,000; if no leader's raise reaches it, stop and say so.
QA: capture an open lot and its card before and after the $995 to $1,000 leader's raise and the scheduled edit, at 1280 and 390, and cite the paths.
