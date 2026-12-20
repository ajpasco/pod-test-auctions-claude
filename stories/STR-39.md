# STR-39: My bids
Requirements: REQ-7
Visible: yes
Product: yes
Files: api/app/routers/my_bids.py, api/app/auctions/my_bids.py, api/tests/auctions/test_my_bids.py, web/app/(account)/my-bids/**, web/components/my-bids/**, web/lib/features/my-bids.ts, web/lib/api/my-bids.ts, web/e2e/my-bids.spec.ts
## What
- A bidder opens [My bids](../docs/mockup.html#b-mybids) and sees every lot they bid on, with the price, their own maximum and the time left.
- Each is labelled Leading, Outbid, Won, Lost or Cancelled, in words with an icon.
- Selecting one opens the lot. Labels and prices change live.
- [Empty](../docs/mockup.html#b-mybids-empty), it says "You haven't bid yet." with a link to the live auctions.
## Out of scope
The link from a won lot to its order (STR-43).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| One lot in each of the five states | works | Each has the right label, price and maximum |
| Three bids on one lot | edge | One row, with the highest maximum |
| Outbid while the page is open | works | Leading becomes Outbid within 1 second |
| The auction closes while the page is open | edge | Won or Lost, with no countdown |
| No bids | edge | The empty message and link |
| Another account calls the API | fails properly | It gets only its own bids |
| Signed-out visitor | fails properly | Asked to sign in |
## Notes
Needs STR-30 and STR-32.
Time left stays on one line at 390 pixels (BUG-5).
