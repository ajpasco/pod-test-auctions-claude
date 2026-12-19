# STR-32: Close auctions on time
Requirements: REQ-4, REQ-2, REQ-10
Visible: yes
Product: yes
Files: api/app/auctions/closing.py, api/app/log/reveals.py, api/app/payments/fees.py, api/app/payments/opening_orders.py, api/app/listings/lot_view.py, api/app/seed/closed.py, api/tests/auctions/test_closing.py, api/tests/payments/test_fees.py, web/components/bid-panel/**, web/components/closed-result/**, web/e2e/close.spec.ts
## What
- The worker closes each auction within 1 second of its end, once, and as soon as it is back if it was down.
- The highest maximum wins, the earlier one on a tie. The log gains the revealed maximums and salts, then the closed entry, which is always last.
- A sold lot replaces the bid form with the [winning price, the winner as a bidder number and the closing time](../docs/mockup.html#v-closed). The winner also sees ["You won"](../docs/mockup.html#b-won).
- A lot with no bids shows as [Unsold](../docs/mockup.html#v-unsold), with its starting price, closing time, "No bids, so there is no winner." and its log.
- A sold auction gets one order: final price, 5% fee, amount owed, and a deadline 48 hours after the close.
- Sample data adds the Technics sale: nine bids, $780, and an unsold lamp.
## Out of scope
**Verify result** (STR-33), emails (STR-42) and paying (STR-43, STR-44).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Auction with bids reaches its end | works | Sold within 1 second; open pages change without a reload |
| Auction with none | works | Unsold, with no order |
| Stop the worker at the end, then start it | edge | Closed once on its first pass, with one order |
| Two workers at once | edge | One closed entry and one order |
| A bid extends the end just as the worker looks | edge | It is not closed early |
| A bid reaches the server after the end but before the close | fails properly | Refused, and not in the result |
| An error halfway through a close | fails properly | Nothing is saved; the next pass closes it; Sentry has one event |
| Equal highest maximums | edge | The earlier bid wins at that amount |
| Fees on $780, $10.10 and $10.30 | edge | $39, $0.51 and $0.52; fee plus owed equals the price |
| Cancelled auction past its end | edge | Never closed or revealed |
## Notes
Needs STR-28 and STR-29.
The closed entry's fingerprint is the final fingerprint.
