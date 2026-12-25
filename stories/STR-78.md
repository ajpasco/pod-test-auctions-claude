# STR-78: Verify screens and emails as drawn
Requirements: REQ-10, REQ-7, REQ-1, REQ-14
Visible: yes
Product: yes
Files: web/components/verify-result/**, web/components/dialog/**, web/components/cancel-listing/cancel-listing.tsx, web/components/listing-published/listing-published.tsx, web/components/receipt-check/**, web/e2e/verify-bid.spec.ts, api/app/notify/email.py, api/tests/notify/test_layout_drawn.py, web/app/(account)/check-email/**, web/app/(account)/confirm-email/**, web/components/confirm-email/**, web/components/empty-state/**, web/e2e/verify-drawn.spec.ts
## What
- BUG-166: while the checks run, "Checking the result" has no close button, as [Checks running](../docs/mockup.html#v-checking) draws it. Escape still closes it (REQ-14 AC5).
- BUG-272: "Cancel this listing?" and "Your listing is published" have no close (X) button, as [Cancel a listing](../docs/mockup.html#s-cancel) and [Published](../docs/mockup.html#s-published) draw them. Escape, **Keep listing** and **See my listings** still close them.
- BUG-271: the running line and its spinner sit in a grey panel, as v-checking draws them.
- BUG-251: [Verify a bid](../docs/mockup.html#b-verify)'s column is 472 pixels wide. A closed [Receipt found](../docs/mockup.html#v-receipt) shows the code only in its marked entry, and its **Verify result** runs the checks at once, without opening the lot. A live receipt keeps its copy box.
- BUG-20: every email's text column is 560 pixels wide, with 20 pixels between the button and the small words under it, as [Outbid](../docs/mockup.html#m-outbid) draws it.
- BUG-47: at 390, "Check your email" and a used or expired confirmation link put the icon 16 pixels below the header and the text 16 from the sides, as [Confirmation link used or expired](../docs/mockup.html#v-confirm-expired) draws it.
## Out of scope
Closed auctions on Verify a bid (STR-72). Monospaced codes (BUG-95, STR-73). The header on the link pages, which the mockup leaves out (BUG-3).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| **Verify result** on lot 1254 with a slow log, at 1280 and 390 | works | No close button; the running line in a grey panel; matching v-checking |
| Escape while checking | fails properly | The dialog closes and no result follows |
| "Cancel this listing?" and "Your listing is published", at 1280 and 390 | works | No close button, matching s-cancel and s-published; Escape closes each |
| Checking, dark setting | edge | The panel's grey from `styles/tokens.css` |
| Verify a bid, at 1280 and 390 | works | A 472-pixel column, matching b-verify |
| A Technics code, at 1280 and 390 | works | No separate code box; the code in the marked entry; matching v-receipt |
| Its **Verify result** | works | "Result verified" follows the checks, with no lot dialog |
| A live receipt | edge | Its copy box stays, matching b-live-receipt |
| The outbid email, at 1280 and 390 | works | A 560-pixel column; 20 pixels to "Turn off outbid emails"; matching m-outbid |
| "Check your email" and an expired link, at 390 | works | Icon 16 pixels below the header, text 16 from the sides, matching v-check and v-confirm-expired |
## Notes
Needs STR-2, STR-4, STR-8, STR-33, STR-36, STR-73, STR-74 and STR-75.
Closes BUG-166, BUG-272, BUG-271, BUG-251, BUG-20 and BUG-47: each bug gets its own `Status: fixed` when this story merges.
QA: for each bug, capture the app and the mockup at 1280 and 390 and cite both paths.
BUG-251: the locked `web/e2e/verify-bid.spec.ts:175` expects **Verify result** to link to `/lots/1254`. Change it with `Test-change: STR-36`.
It builds after STR-73 (`receipt-check`), STR-74 (`listing-published`) and STR-75, which gives the shared dialog a way to leave out its close button; this story reuses it.
