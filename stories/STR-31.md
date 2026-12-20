# STR-31: Reconnecting
Requirements: REQ-5, REQ-12
Visible: yes
Product: yes
Files: web/lib/live.ts, web/tests/reconnect.test.ts, web/components/live-provider/**, web/components/bid-panel/**, web/components/lot-dialog/**, web/components/lot-card/**, web/components/bid-form/**, web/components/bid-review/**, web/e2e/reconnect.spec.ts
## What
- When the live connection drops, the lot shows ["Reconnecting"](../docs/mockup.html#b-reconnect), calls the price and end the last known ones, and disables bidding.
- It tries again with growing waits. Once back, it fetches the current state, and bidding works again.
- An amount already typed stays.
## Out of scope
Working offline.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Cut the connection with a lot open | fails properly | "Reconnecting", last known price and end, **Review bid** disabled |
| A rival bids during the cut, then it returns | works | The new price shows, and bidding works |
| A late bid extends the end during the cut | edge | On return the lot shows the new end |
| Cut it during review | edge | **Confirm bid** is disabled and the amount is kept |
| Restart an API copy with 100 viewers | edge | All return, at spread-out times |
| A cut shorter than a second | edge | No lost update |
| Wake a laptop after an hour | edge | It reconnects with a new ticket and the right state |
## Notes
Needs STR-30.
