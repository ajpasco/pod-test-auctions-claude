# STR-61: The receipt tells a tied bidder the truth and follows the lot live
Requirements: REQ-22, REQ-21, REQ-5
Visible: yes
Product: yes
Files: web/components/bid-receipt/**, web/components/bid-refused/**, web/lib/live.ts, web/tests/live.test.ts, web/e2e/bid.spec.ts, web/e2e/bid-refused.spec.ts
## What
- When a bid is accepted but another bidder still leads, the [receipt](../docs/mockup.html#b-accepted-out) says "Bid accepted. Another bidder is still ahead." It no longer says "Another bidder's maximum is higher."
- The receipt and the refusal screens, such as [Bid not accepted](../docs/mockup.html#b-ended) and [price moved](../docs/mockup.html#b-moved), show the lot's price, bid count and time left live, like the lot.
- If the connection drops, they mark the price as last known. They never show a price as current that is not.
## Out of scope
The bid review's live price (BUG-174), and the report link on refusals (STR-62).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Lot 1308 at $128,500; A's maximum $129,000; B enters $129,000 | works | B's receipt says "Bid accepted. Another bidder is still ahead." and the price is $129,000 |
| A rival's maximum is higher than the new bid | works | The same sentence |
| Any accepted, outbid receipt | edge | "Another bidder's maximum is higher." never appears |
| Another bid arrives while the receipt is open | works | Price and bid count change within 1 second |
| A late bid extends the end while the receipt is open | edge | The new end and time left show within 1 second |
| Another bid arrives while a refusal screen is open | works | Its price changes within 1 second |
| The connection drops on the receipt and on a refusal screen | fails properly | The price is marked as last known, then catches up on return |
| The lot closes while the receipt is open | edge | It shows the lot as closed |
## Notes
Needs STR-25, STR-26, STR-27, STR-29 and STR-31.
Both screens read the lot through `withLive` (rule 23 of `rules/nextjs.md`).
Open bugs this story fixes: BUG-190. The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.
