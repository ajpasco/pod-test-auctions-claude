# STR-16: Open a lot
Requirements: REQ-2, REQ-3, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/lots.py, api/app/listings/lot_view.py, api/tests/listings/test_lot_view.py, web/app/(public)/layout.tsx, web/app/(public)/@dialog/**, web/app/(public)/lots/**, web/components/lot-dialog/**, web/components/lot-card/**, web/components/bid-panel/**, web/lib/api/lots.ts, api/app/listings/errors.py, web/e2e/lot.spec.ts
## What
- Selecting a card opens the [lot in a dialog](../docs/mockup.html#v-lot) over the catalog. Its own web address shows the same dialog over the catalog.
- The dialog shows the first photo, description, location, status, lot number, category, title, seller, price, bid count, countdown, end time and increment.
- The bid area depends on the viewer. A visitor sees "Sign in to bid or watch. Lotline is invite-only." The seller sees ["You can't bid on your own listing."](../docs/mockup.html#s-lot) An unconfirmed user sees ["Confirm your email to bid or sell."](../docs/mockup.html#b-unconfirmed) with **Send again**.
- A [scheduled lot](../docs/mockup.html#b-scheduled) shows its starting price, its start and "Bidding opens when the auction starts."
- On a phone, the order is photo, bidding controls, description.
## Out of scope
Photo buttons and zoom (STR-17), the bid form (STR-25), the log (STR-28) and closed lots (STR-32).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Open a card, then press Back or Escape | works | The dialog opens and closes, and the catalog keeps its place |
| Open the lot's address directly, and reload it | works | The same dialog over the catalog |
| View as visitor, seller, unconfirmed user and bidder | works | Each sees their own message; the seller has no bid form |
| Scheduled lot | edge | Its start and starting price, with no countdown to an end |
| Unknown lot number, or a draft's | fails properly | A not-found message with a link to the auctions |
| 2,000-character description at 390 by 700 pixels | edge | The dialog scrolls inside and stays under 90% of the height |
| Read the API's answer as a visitor | edge | No maximum, leader or email |
## Notes
Needs STR-13 and STR-15.
Keep the bid area high enough to see at 390 by 700 without scrolling (BUG-1), and the close button level with the heart's place (BUG-4).
The local database `lotline_dev` is shared by every worktree and may hold sample lots from before BUG-67 and BUG-79, with the old numbers and sellers, which loading again does not correct. Before comparing with the mockup, set `POD_DATABASE` to a new name and load the sample data there.
