# STR-81: The bid form and its review follow the live lot
Requirements: REQ-3, REQ-5, REQ-18, REQ-21
Visible: yes
Product: yes
Files: web/components/lot-dialog/lot-dialog.tsx, web/components/bid-panel/**, web/components/bid-form/**, web/components/bid-review/**, web/components/bid-refused/**, web/components/report-refusal/**, web/lib/api/bids.ts, api/app/auctions/errors.py, web/e2e/bid.spec.ts, web/e2e/bid-refused.spec.ts, web/e2e/report-refusal.spec.ts, web/e2e/bid-review-live.spec.ts, web/e2e/bid-panel-status.spec.ts, web/e2e/bid-form-messages.spec.ts
## What
- BUG-152 and BUG-143 (audit item 1): while a lot is open, another bidder's bid moves the bid form with the lot within 1 second (REQ-5 AC1): the field's amount, its minimum and "Enter $X or more." follow the new price (REQ-3 AC8). A bidder who is outbid on the open lot gets the outbid form of [b-outbid](../docs/mockup.html#b-outbid): "Your maximum", with "Enter $132,000 or more." in BUG-143's example, not the leader's "Raise your maximum".
- BUG-152, BUG-137 and BUG-174 (item 1): [Review bid](../docs/mockup.html#b-review) shows the lot's current bid and counts down to its current end, after another bid and after an extension (REQ-3 AC10, REQ-5 AC1). While the connection is down the review marks the price and end as last known, "Last known bid" and "Last known end" as the lot does in [b-reconnect](../docs/mockup.html#b-reconnect), and Confirm bid stays disabled (REQ-5 AC2). After a refusal, reviewing again never brings back an older price (REQ-21 AC4).
- BUG-389 and BUG-168 (item 12): when the open lot turns Live, the panel shows what a reload shows: the bid form for a bidder, "Sign in to bid or watch. Lotline is invite-only." for a visitor. When it is cancelled, the panel says "This auction was cancelled." (or "This auction was removed by an admin. No one won, and no payment is due." for a removal, [b-cancelled](../docs/mockup.html#b-cancelled)) with no form, and an open review confirmed then gets the ended step's **Back to lot**, never another **Confirm bid**.
- BUG-189 (item 2): the leader's warning reads only "Raising your maximum may move the price up by as much as $X.", as [b-raise](../docs/mockup.html#b-raise) draws it and the founder accepted at phase 2 STOP 1 (`docs/prd.md`, Assumptions, "Leader's raise"); it no longer says the old maximum "is holding the price down".
- BUG-188 (item 6): an amount out of range shows the range the check accepts, from the lot's minimum for this bidder (REQ-3 AC9, "using that lot's minimum"): a leader with a $500 maximum at a $300 price who types $400 sees "Enter $500.01 to $1,000,000.", not "Enter $510 to $1,000,000.".
- BUG-187 (item 31): an outbid bidder with a maximum on a live lot sees "Your maximum is $X." above the form, as a leader does and as b-outbid draws it ("Your maximum is $4,800.").
- BUG-213 (item 26): the cap refusal still shows "Your maximum is already $1,000,000, the highest allowed." on screen (REQ-3 AC9), but **Report a problem** writes "Your maximum is already the highest allowed." in the email's body, so the report leaves out the maximum (REQ-18 AC4). The PRD wins over the old body, as the founder ruled on 2026-12-24 (BUG-213).
## Out of scope
The live message itself, `web/lib/live.ts`, `web/components/live-provider/**` and `api/app/live/**`: STR-82 adds the increment and a scheduled lot's start to it. `web/components/closed-result/**` (STR-83), `web/components/lot-dialog/lot-dialog.module.css` and `use-close.ts` (STR-85). BUG-150 and BUG-157, the same cause, which the founder did not list. BUG-207, the report test's gap.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-5 AC1: Priya has lot 1309 open at $510 and Maximiliana bids | works | Within 1 second the price, the field's minimum and "Enter $X or more." move to the new price, with no reload (BUG-152) |
| REQ-3 AC10: Garage reviews $200 on lot 2001 at $105 and Theo bids $140 | works | Within 1 second the review says "Current bid $115", the lot's price (B F4) |
| REQ-3 AC8: Theo opens 1291 at $4,650, Priya bids $6,200, then Theo reviews $6,500 | works | The review says "Current bid $5,025"; the field read "Enter $5,050 or more." (R4 F1) |
| REQ-5 AC1: Priya ($131,000) leads 1308 with the lot open, and Theo bids $140,000 | works | "You've been outbid", the "Your maximum" form with "Enter $132,000 or more.", and Review bid shows the outbid review (BUG-143) |
| REQ-21 AC4: after "The price has moved", another bid arrives and the bidder reviews again | edge | The refusal and the new review show the current price and range; the price never goes back (R19 F1) |
| REQ-3 AC10: a late bid extends the lot while its review is open | edge | The review's Time left counts to the new end, and does not stop at 0s (BUG-137) |
| REQ-5 AC2: the connection drops with a review open | fails properly | The review says "Last known bid" and "Last known end", and Confirm bid is disabled (BUG-174) |
| REQ-5 AC1: a Scheduled lot opens while a bidder and a visitor have it open | works | Within 1 second the bidder gets "Your maximum" and Review bid, the visitor "Sign in to bid or watch. Lotline is invite-only." (BUG-389) |
| REQ-5 AC1: the seller cancels a lot a bidder has open, review open | fails properly | "This auction was cancelled." with no form; confirming gives the ended step's Back to lot, and Confirm bid is not offered again (BUG-168) |
| REQ-5 AC1: an admin removes a lot a bidder has open | edge | "This auction was removed by an admin. No one won, and no payment is due." with no form |
| REQ-3 AC5: leader at $105 against a $100 rival reviews $110 | works | "Raising your maximum may move the price up by as much as $5." and no "holding the price down" (BUG-189) |
| REQ-3 AC5: Priya's $645 under Garage's $650 on 1302, Garage reviews $700 | works | "Raising your maximum may move the price up by as much as $10." |
| REQ-3 AC5: a leader not at their maximum, and a bidder who is not leading, review | works | No warning |
| REQ-3 AC9: a leader with a $500 maximum at $300 types $400 | fails properly | "Enter $500.01 to $1,000,000." beside the field (BUG-188) |
| REQ-3 AC9: Priya, leading 1308 with $131,000, types $131,000 | fails properly | "Enter $131,000.01 to $1,000,000." |
| REQ-3 AC9: a bidder who is not leading types an empty or wrong amount on 1308 | works | "Enter $129,000 to $1,000,000." as now |
| REQ-3 AC9: $500.01 from that leader | works | Accepted, as the API already accepts it |
| REQ-3 AC12: an outbid bidder opens the lot again | works | "Your maximum is $131,000." above the "Your maximum" form (BUG-187) |
| REQ-18 AC4: Priya's own $1,000,000 is placed, then her older review is confirmed | fails properly | On screen "Your maximum is already $1,000,000, the highest allowed."; the decoded report body says "Your maximum is already the highest allowed." and holds no "$1,000,000" (BUG-213) |
| REQ-18 AC4: the price-moved refusal's report | works | Body as now: lot, title, time and "The price has moved. Enter $132,000 to $1,000,000." |
## Notes
Needs none.
Closes BUG-143, BUG-152, BUG-137, BUG-174, BUG-168, BUG-389, BUG-189, BUG-188, BUG-187 and BUG-213: each bug gets its own `Status: fixed` when this story merges (the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card)).
`web/e2e/bid.spec.ts` is locked by STR-25; change line 135 ("Enter $131,500 to $1,000,000." becomes "Enter $131,000.01 to $1,000,000.") and the comment at 132 with `Test-change: STR-25` (BUG-188).
`web/e2e/bid-refused.spec.ts` is locked by BUG-133 and STR-26; change line 280 (the warning's words) with `Test-change: BUG-133`, and the test's name at 266 and the checks at 296 and 302, which look for "holding the price down" and could then never fail, with `Test-change: STR-26` (BUG-189).
`web/e2e/report-refusal.spec.ts` is locked by STR-62; change line 179 (the report holds the whole on-screen message) with `Test-change: STR-62`, with `Why:` and `To pass as written:` as BUG-213 asks; line 178, the message on screen, stays (BUG-213).
The live lot already comes through `useLive` in `lot-dialog.tsx`; this story reads it and does not change `web/lib/live.ts` or the live provider. The viewer's new minimum, range and own maximum come from reading the lot again (`readLotNow` in `web/lib/api/bids.ts`) when the live price, bid count or status changes: STR-82 adds the increment to the live message side by side, so this story must not wait for it. If the fix cannot be done inside these Files, stop and say so.
BUG-213 says to fix it with BUG-207, a test gap the founder did not list; checking the decoded body, as the matrix asks, is what BUG-207 asks. BUG-207 stays open unless the founder adds it.
QA: capture the review, the outbid form and the leader's warning at 1280 and 390 beside b-review, b-outbid and b-raise, and cite both paths.
