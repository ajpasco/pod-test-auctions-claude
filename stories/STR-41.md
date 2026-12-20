# STR-41: Outbid and ending-soon emails
Requirements: REQ-7, REQ-3
Visible: yes
Product: yes
Files: api/app/auctions/bidding.py, api/app/routers/bids.py, api/app/notify/due.py, api/app/notify/messages/outbid.py, api/app/notify/messages/ending_soon.py, api/tests/notify/test_bidding_emails.py
## What
- A bidder whose maximum is passed gets an [outbid email](../docs/mockup.html#m-outbid) with the price, their maximum and the end, and a button to raise.
- Anyone who watches or bid on a lot gets an [ending-soon email](../docs/mockup.html#m-ending) once, when it has an hour or less left.
- Both link to the lot and to Settings.
## Out of scope
Emails at the close (STR-42).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Bidder B passes bidder A | works | A gets one email with the right amounts, and B gets none |
| A is outbid, raises to lead, and is outbid again | edge | Two emails, one for each time |
| A new bid that is outbid at once | edge | No email, because the receipt already said so |
| The bid's transaction fails | fails properly | No email |
| Lot with 61 minutes left, then 60 | edge | Only at 60, once, to each watcher and bidder |
| A user who both watches and bid | edge | One ending-soon email |
| Late bids extend the auction | edge | No second ending-soon email |
| The worker is down for the last hour | edge | None is sent after the close |
| Either email turned off | edge | Not sent |
## Notes
Needs STR-27 and STR-40.
