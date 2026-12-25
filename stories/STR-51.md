# STR-51: Delete an account
Requirements: REQ-15, REQ-11
Visible: yes
Product: yes
Files: api/app/routers/account.py, api/app/accounts/deletion.py, api/app/listings/lot_view.py, api/app/payments/orders.py, api/app/accounts/profiles.py, api/app/admin/log_view.py, api/app/db/models.py, api/tests/accounts/test_deletion.py, web/app/(account)/settings/**, web/components/delete-account/**, web/components/lot-dialog/**, web/lib/api/account.ts, api/app/accounts/errors.py, api/app/accounts/sessions.py, web/e2e/delete-account.spec.ts
## What
- In [Settings](../docs/mockup.html#b-settings), **Delete account** opens a [dialog](../docs/mockup.html#b-delete) that says what is erased and asks for the password.
- The email, display name and password are erased, and the person is signed out everywhere. Their listings without bids are cancelled.
- Their log entries stay, with nothing linking the bidder number to them. Closed listings and admin entries about them show "Deleted user". Ratings they wrote name no one, like every comment (REQ-9 AC2, BUG-110).
- No stored row links any of their bidder numbers to their account, directly or through orders, ratings or notices. Their orders point to one shared "Deleted user" row and keep their amounts, the ratings they wrote lose their writer, and their notice rows are deleted.
- [It is refused, with the reason](../docs/mockup.html#b-delete-blocked), while they have a live bid, an open listing with bids, or an order awaiting payment as buyer or seller.
## Out of scope
Undoing a deletion.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Delete a settled account | works | Signed out on two devices; the email can be used again with a new invite |
| Wrong password | fails properly | "That password isn't right.", and nothing is deleted |
| A live bid, an open listing with bids, and an order to pay | fails properly | Refused, naming each with its count |
| Listings Scheduled, and Live with no bids | edge | Both are cancelled, with log entries |
| A bid on their listing arrives at the same moment | edge | Either the deletion is refused or the bid is |
| Verify an auction they won | edge | Every check still passes |
| Search every table and the saved logs for their email and name | edge | Neither is found, and `auction_bidders` has no link |
| Join every table to their old account ID, directly and through orders, ratings and notices | edge | Nothing is found |
| An order they won or sold, after deletion | edge | It keeps its price, fee and seller amount, and points to the shared "Deleted user" row |
| Their old lot, rating and admin entry | works | "Deleted user" on the lot and the admin entry; the rating names no one |
| An email still waiting to be sent to them | edge | Never sent |
| Another account calls the API for them | fails properly | Refused |
| Two deleted accounts bid on one lot, then a visitor opens it | edge | The lot opens (BUG-104) |
## Notes
Needs STR-9, STR-23, STR-33, STR-43 and STR-46.
BUG-104 is fixed before this story: a visitor's lot lookup must not match the empty bidder links that deleted accounts leave.
The joins through orders, ratings and notices are correction C-3 of the phase 2 PRD (REQ-15 AC3).

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

For batch QA (the founder's answer, Opus 5.6, for the founder, msg_888c5af402b1): STR-47 stores ratings in the same batch, so batch QA deletes an account that has written a rating and checks that no link to it is left.

Also for batch QA (the founder's answer, Opus 5.6, for the founder, msg_ba46d806760d): a sale that ends Unpaid, then the seller deletes their account, then the buyer opens the order. It shows "Deleted user" and still opens.
