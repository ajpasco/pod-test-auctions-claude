# STR-30: Know at once when you're outbid
Requirements: REQ-5
Visible: yes
Product: yes
Files: api/app/routers/live.py, api/app/routers/live_tickets.py, api/app/live/**, api/tests/live/test_own_status.py, web/lib/live.ts, web/components/live-provider/**, web/components/outbid-notice/**, web/components/bid-panel/**, web/app/layout.tsx, web/lib/api/live-tickets.ts, web/e2e/outbid.spec.ts
## What
- A signed-in bidder's own status on a lot, ["You're winning"](../docs/mockup.html#b-leading) or ["You've been outbid"](../docs/mockup.html#b-outbid), changes within 1 second.
- When someone outbids them, a notice on whatever page they are on names the lot. Selecting it opens the lot, with the bid field filled in to raise.
- The browser proves who it is with a ticket that works once, for one minute, sent as its first message.
## Out of scope
The outbid email (STR-41).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Outbid while on the lot | works | The status changes within 1 second, with words and an icon |
| Outbid while on another page | works | A notice names the lot, and selecting it opens the lot |
| Leader raises their own maximum | edge | No notice |
| Outbid on two lots at once | edge | Both notices can be read and opened |
| Ticket used twice, expired, or made up | fails properly | Public updates only, with no status |
| Another user watches the same lot | edge | They get no status that is not theirs |
| Sign out with the page open | edge | Status messages stop |
| Screen reader and keyboard | edge | The notice is announced and can be reached and closed |
## Notes
Needs STR-29.
The ticket is never in an address.
