# STR-42: Emails when an auction closes
Requirements: REQ-7, REQ-4
Visible: yes
Product: yes
Files: api/app/auctions/closing.py, api/app/notify/messages/won.py, api/app/notify/messages/lost.py, api/app/notify/messages/sold.py, api/app/notify/messages/unsold.py, api/tests/notify/test_close_emails.py
## What
- At the close, the winner gets [You won](../docs/mockup.html#m-won), with the price and payment deadline.
- Every other bidder gets [You didn't win this one](../docs/mockup.html#m-lost), with a link to check the result.
- The seller gets [Your item sold](../docs/mockup.html#m-sold), with the fee and amount owed, or [No bids this time](../docs/mockup.html#m-unsold).
- Their rows are written in the closing transaction, so a restart loses none and repeats none.
## Out of scope
Payment emails (STR-44, STR-45). Won and sold emails link to the lot until the order page exists (STR-43).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Close with three bidders | works | One won, two lost and one sold email |
| Close with no bids | works | One unsold email |
| Stop the app at the end time, then start it | edge | One close, with one email to each person |
| The close fails halfway, then succeeds | fails properly | One email each |
| A bidder with five bids | edge | One email |
| Lost and unsold turned off | edge | Not sent; won and sold still are |
| Cancelled auction | edge | None of these |
## Notes
Needs STR-33 and STR-40.
