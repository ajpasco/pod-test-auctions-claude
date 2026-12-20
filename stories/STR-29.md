# STR-29: Prices and end times update live
Requirements: REQ-5, REQ-16
Visible: yes
Product: yes
Files: api/app/main.py, api/app/routers/live.py, api/app/live/**, api/tests/live/test_live.py, web/lib/live.ts, web/tests/live.test.ts, web/components/live-provider/**, web/components/lot-dialog/**, web/components/lot-card/**, web/components/featured-banner/**, web/app/layout.tsx, web/e2e/live.spec.ts, web/components/my-listings/**
## What
- On every open page, a lot's price, bid count, status and end time change within 1 second of a bid, without a reload: on [cards and the banner](../docs/mockup.html#v-browse) and in the [lot](../docs/mockup.html#v-lot).
- Everyone watching sees the same price and end.
- Each API copy listens to the database and sends its viewers the lot's whole current state, at most once every 200 ms for each lot.
- The browser asks for the lots it shows, at most 100.
## Out of scope
The viewer's own status and notices (STR-30), and "Reconnecting" (STR-31).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Two browsers open a lot and one bids | works | The other shows the new price, count and end within 1 second |
| The same lot on a card and in the banner | works | Both change |
| Two API copies, a viewer on each | edge | Both viewers get the same state |
| A bid whose transaction rolls back | fails properly | No message |
| 50 bids in a second | edge | At most 5 or 6 messages to a viewer, and the last has the final price |
| Connect from another Origin | fails properly | Refused |
| Ask for 101 lots, a draft, or send junk | fails properly | Refused with no crash; other viewers are unaffected |
| Read every message | edge | No leader, maximum or account |
| Leave the page | edge | The server drops the connection and keeps no state |
## Notes
Needs STR-20 and STR-27.
My listings updates live too (REQ-5 AC1): price, bids, status and time left.
