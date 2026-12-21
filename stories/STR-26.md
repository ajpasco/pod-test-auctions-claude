# STR-26: When a bid is refused or fails
Requirements: REQ-3, REQ-4, REQ-11, REQ-12, REQ-16
Visible: yes
Product: yes
Files: api/app/listings/lot_view.py, api/tests/listings/test_raise_warning.py, web/components/bid-panel/**, web/components/bid-review/**, web/components/bid-refused/**, web/components/bid-form/**, web/lib/api/bids.ts, web/e2e/bid-refused.spec.ts
## What
- If the price passed the maximum before confirming, [The price has moved](../docs/mockup.html#b-moved) shows the new minimum with the amount kept.
- If the auction ended, [Bid not accepted](../docs/mockup.html#b-ended) says "This auction has ended." and that there is no receipt.
- Over 20 bids in 60 seconds shows ["You're bidding too fast. Wait a minute and try again."](../docs/mockup.html#b-fast)
- A failure, or no answer in 10 seconds, shows ["That didn't go through. Try again."](../docs/mockup.html#b-failed) Trying again never places a second bid.
- A leader whose maximum equals the current price, once a rival has bid, is [warned in the review](../docs/mockup.html#b-raise) that raising it may move the price.
- A [suspended account](../docs/mockup.html#b-suspended) sees why it can't bid, in place of the form.
## Out of scope
Suspending an account (STR-49). Tests set the state directly.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| A rival passes the maximum during review | fails properly | The new minimum, the amount kept, no receipt |
| The auction ends during review | fails properly | "This auction has ended.", with no receipt |
| The API takes the bid but its answer is lost, then **Confirm bid** again | edge | One bid, and its receipt appears |
| No answer for 10 seconds | fails properly | The shared message, the amount kept, and no receipt |
| 21st bid in a minute | fails properly | The message; it works a minute later |
| Leader at $104 with a rival at $103 raises to $200 | edge | The warning says the price may rise by as much as $5, one increment at $104, and never $4; it becomes $108 |
| Leader at $105 with a rival at exactly $100 (price $105) raises to $200 | edge | The same warning, as much as $5; the price stays $105 |
| Leader whose maximum is above the price, or the only bidder | edge | No warning |
| Suspended account opens a live lot | fails properly | The notice, with no form |
## Notes
Needs STR-25.
The form keeps one client token from review until a receipt or a refusal.
The warning's amount is one increment at the current price, never the exact rise, which would reveal the runner-up's maximum (founder, 2026-12-21; BUG-133). It shows to every leader at their own maximum once a rival has bid, so whether it shows reveals nothing either (BUG-133 review).
