# STR-13: Price rule and increment table
Requirements: REQ-3, REQ-10
Visible: no
Product: no
Files: api/app/auctions/price.py, api/app/auctions/increments.py, api/tests/auctions/test_price.py, web/lib/verify/price.ts, web/lib/verify/increments.ts, web/tests/price.test.ts, tests/vectors/price.json, tests/vectors/increments.json
## What
- One pure function turns the maximums, in order, into the leader and the price. One table gives the increment for an amount.
- The price is the second-highest maximum plus its increment, never above the leader's maximum. With one bidder it is the starting price.
- Only each bidder's highest maximum counts. On a tie, the earlier bid leads.
- A second function gives the lowest maximum a bidder may enter next.
- The same rules exist in Python and JavaScript and run the same shared cases.
## Out of scope
Accepting or storing bids (STR-24).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| PRD example: leader at $129,000, then a $131,000 maximum | works | The new bidder leads at $129,500 |
| PRD example: a $129,000 maximum against $129,000 | edge | The earlier bidder leads at $129,000 |
| Technics example: $790 against $770 | works | $780 |
| Maximums of $104 and $103, then $104 raised to $200 | edge | $104, then $108 |
| One bidder who raises twice | edge | The price stays at the starting price |
| $9.99, $10, $99.99, $100, $499.99, $500, $999.99, $1,000, $9,999.99, $10,000, $99,999.99 and $100,000 | edge | The increment on each side of every step matches the table |
| No maximums, or one below the starting price | fails properly | A named error, never a price |
| The shared vectors in pytest and Node | works | Identical results |
## Notes
Needs STR-1.
