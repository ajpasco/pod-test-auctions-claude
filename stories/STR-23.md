# STR-23: Seller cancels a listing
Requirements: REQ-2, REQ-10
Visible: yes
Product: yes
Files: api/app/routers/listings.py, api/app/auctions/cancelling.py, api/tests/auctions/test_cancelling.py, web/app/(sell)/my-listings/**, web/components/my-listings/**, web/components/cancel-listing/**, web/components/bid-panel/**, web/lib/api/listings.ts, api/app/auctions/errors.py, web/e2e/cancel-listing.spec.ts
## What
- A seller chooses **Cancel** on a listing with no bids and confirms in [Cancel this listing?](../docs/mockup.html#s-cancel)
- The listing shows as Cancelled, leaves the live and scheduled views, and keeps its page, where nobody can bid. It cannot be reopened.
- The auction's log gains a cancelled entry as its last one.
- If a bid arrived first, it is refused with ["This auction has a bid, so it can't be changed."](../docs/mockup.html#s-edit-refused)
## Out of scope
Removal by an admin (STR-48).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Cancel a Live listing with no bids | works | Cancelled everywhere, with one cancelled entry |
| Cancel a Scheduled listing | works | Cancelled, and it never opens |
| **Keep listing** | works | Nothing changes |
| A bid exists, or arrives at the same moment | fails properly | The PRD's message if the bid was first; otherwise the bid is refused |
| Cancel twice | edge | One entry and the same answer |
| Edit a cancelled listing | fails properly | Refused |
| Another seller cancels it | fails properly | Refused |
## Notes
Needs STR-22.
Write `cancelling.cancel` so an admin's removal can call it with a reason.
