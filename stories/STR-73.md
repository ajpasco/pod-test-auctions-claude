# STR-73: The bid log and lot dialog as drawn
Requirements: REQ-10, REQ-4, REQ-11, REQ-26, REQ-14
Visible: yes
Product: yes
Files: web/components/bid-log/**, web/components/lot-dialog/**, web/components/lot-photos/**, web/components/copy-code/**, web/components/receipt-check/receipt-check.module.css, web/styles/tokens.css, web/styles/fonts/**, web/app/layout.tsx, web/e2e/close.spec.ts, web/e2e/lot-drawn.spec.ts
## What
- BUG-165: an Unsold lot's closed entry shows "Unsold" at its right, as the [unsold result's log](../docs/mockup.html#v-unsold-result) draws it.
- BUG-239: a [cancelled lot](../docs/mockup.html#b-cancelled) shows no price block: under the title and seller come the message, then its log.
- BUG-148: the photo buttons have no border and sit 8 pixels apart, as the [lot](../docs/mockup.html#v-lot) draws them.
- BUG-147: on a 360×640 screen with the bid form open, Watch, Close, Zoom, the photo's place and the photo buttons never overlap (REQ-14 AC4).
- BUG-209: the price and time left are 32 pixels at 1280, classic scrollbar or not, and 24 at 670 and below, side by side down to 390, as the [lot](../docs/mockup.html#v-lot) draws them. The countdown never wraps (REQ-26 AC3).
- BUG-95: every receipt code is in Geist Mono, from a new `--mono` token: in bid logs, the receipt's copy field and on [Verify a bid](../docs/mockup.html#b-verify).
## Out of scope
Bid history in the lot (STR-65). The header (STR-69). The support address on refusal screens keeps the body font (BUG-197). The phone close button's height (BUG-4).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| The Unsold lamp's log, at 1280 and 390 | works | "Unsold" beside "Closed · No bids", matching v-unsold-result |
| Lot 1302 removed by an admin, at 1280 and 390 | works | No "Last price"; the message, then the log, matching b-cancelled |
| A lot its seller cancelled | edge | No price block |
| Four photos, at 1280 and 390 | works | Borderless buttons 8 pixels apart, matching v-lot |
| 360×640, a bidder, bid form open | edge | No photo control overlaps another, Watch or Close |
| A live lot at 1280 with a classic scrollbar | edge | Both figures at 32 pixels, matching v-lot |
| The same lot at 600 and 390 | works | 24 pixels, side by side, matching v-lot |
| Codes in the logs, a receipt and Verify a bid | works | Geist Mono, matching v-lot, b-accepted and b-verify |
## Notes
Needs STR-2, STR-16, STR-17, STR-25, STR-28, STR-32, STR-36, STR-48 and STR-60.
Closes BUG-165, BUG-239, BUG-148, BUG-147, BUG-209 and BUG-95: each bug gets its own `Status: fixed` when this story merges.
QA: for each bug, capture the app and the mockup at 1280 and 390 and cite both paths. BUG-147 also at 360×640.
BUG-165: the locked `web/e2e/close.spec.ts:166` matches any "Unsold" in the lot, so scope it to the status tag with `Test-change: STR-32`. New tests go in `web/e2e/lot-drawn.spec.ts`.
STR-75 uses the `--mono` token. STR-65 also changes `bid-log` and `lot-dialog`; whichever builds second merges onto the other.
For the founder: b-cancelled puts the cancelled entry's code at the right. BUG-4, open on purpose, calls that swap with the time a mockup slip, so the code stays where other entries have it. Say if you want it as drawn.

Two-round stop (2026-12-26, after round 2 QA `changes`, .pod/reports/STR-73-qa-20261226T032658Z.md): round 3 was started before the stop was sent; Opus 5.6, for the founder, picked retry (msg_a51e39f2c1d5): "the cause is known, it is one selector, and QA gave the exact case." If review or QA asks for changes again, or CI fails again, stop before another round and bring the options to the founder.

Round 4 (Opus 5.6 for the founder, msg_c8ff18408d0a), after round 3 review `changes` (.pod/reports/STR-73-review-20261226T043528Z.md): option 1, the narrow retry.
1. Repair the locked test as the review says: put back 3052979 with `Restores: 4649b92`, then add the new test again as a pure addition, with its import on its own new line and a true `Why:` line.
2. Put the photo row back as round 2 had it, with the place hidden on short, narrow photos. The new test checks the place only where it shows. Keep the signed-in scrollbar fix (`.dialog > :has(> .lot)`).
3. BUG-281 stays in STR-77; STR-73 does not close it.
4. Change nothing else in this round. If review or QA asks for changes again, or CI fails, stop before another round and bring the options to the founder.
