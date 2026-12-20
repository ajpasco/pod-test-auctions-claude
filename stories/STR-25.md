# STR-25: Place a maximum bid
Requirements: REQ-3, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/lots.py, api/app/listings/lot_view.py, api/tests/listings/test_own_bid.py, web/components/bid-panel/**, web/components/bid-form/**, web/components/bid-review/**, web/components/bid-receipt/**, web/components/copy-code/**, web/lib/api/bids.ts, web/e2e/bid.spec.ts
## What
- A bidder enters a maximum on the [lot](../docs/mockup.html#b-lot). The field starts one increment above the higher of the price and their last maximum, and plus and minus move it by one increment.
- A wrong amount stays in the field with ["Enter $129,000 to $1,000,000."](../docs/mockup.html#b-invalid), using that lot's minimum.
- When no higher bid is possible, the same place says "Bidding has reached the $1,000,000 limit, so no higher bid is possible." A leader whose own maximum is $1,000,000 sees "Your maximum is already $1,000,000, the highest allowed."
- [Review bid](../docs/mockup.html#b-review) shows the lot, current bid, private maximum, time left, the most they could pay, that bids can't be withdrawn, and the test-mode note. **Edit bid** keeps the amount. Only **Confirm bid** submits, and it is [disabled while pending](../docs/mockup.html#b-pending).
- The receipt shows the bid number, a copyable code, the maximum and the price: [leading](../docs/mockup.html#b-accepted) with **View lot**, or [outbid](../docs/mockup.html#b-accepted-out) with **Raise bid**.
- The lot then shows ["You're winning"](../docs/mockup.html#b-leading) with their own maximum, or ["You've been outbid"](../docs/mockup.html#b-outbid).
## Out of scope
Refusals after confirming (STR-26), **Check receipt** (STR-36) and live changes (STR-29, STR-30).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| $131,000 on lot 1308, reviewed and confirmed | works | Receipt: leading at $129,500, bid 48; the lot shows 48 bids |
| $129,000 on lot 1308 | works | Receipt: outbid at $129,000, with **Raise bid** |
| Empty, "abc", $100,000, $1,000,001 and $129,000.555 | fails properly | The range message, the text kept, and no review |
| $129,000.50 | edge | Accepted |
| A lot at $999,900, and a leader whose maximum is $1,000,000 | edge | Each sees its own message above, and no review |
| **Edit bid** | works | The amount is kept and nothing was sent |
| Double click on **Confirm bid** | edge | One bid and one receipt |
| Plus across $100, from $99 | edge | The step changes from $1 to $5 |
| Copy the code | works | The clipboard holds it, and the button says so |
| Another signed-in user opens the lot | edge | They never see this bidder's maximum, on the page or in the API's answer |
## Notes
Needs STR-16 and STR-24.
When a leader enters their own maximum or less, the range message starts at the amount the field was filled in with.
The Review bid button must be in view at 390 by 700 pixels: make the photo smaller if needed (BUG-1).
Give every receipt code its label and space (BUG-4).
Read the bidder and the auction in one snapshot, so that a first bid saved during the read is never shown as "outbid" with no maximum (BUG-92).
Do not offer the bid form on a lot past its end, even before STR-32 closes it (BUG-92).
