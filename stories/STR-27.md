# STR-27: Late bids extend the auction
Requirements: REQ-4, REQ-10
Visible: yes
Product: yes
Files: api/app/auctions/extension.py, api/app/auctions/bidding.py, api/tests/auctions/test_extension.py, web/components/bid-receipt/**, web/e2e/extension.spec.ts
## What
- A bid accepted in the last 2 minutes moves the end to 2 minutes after that bid, with no limit on how often.
- The bid and the extended entry join the log in the same transaction.
- The [receipt](../docs/mockup.html#b-extended) says the bid came in the last two minutes and gives the new end time.
## Out of scope
Showing the new end to other viewers at once (STR-29).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Bid with 1 minute left | works | The end is 2 minutes after the bid; one extended entry; the receipt says so |
| Bid with exactly 2 minutes left, and with 2 minutes 1 second | edge | The first leaves the end where it is or later, never earlier; the second changes nothing |
| Three late bids in a row | works | Three extensions, each from its own bid |
| Leader raises in the last 2 minutes | edge | It extends too |
| A bid refused in the last 2 minutes | fails properly | No extension and no entry |
| A bid that arrives after the end | fails properly | "This auction has ended." and no extension |
| Server clock an hour wrong | edge | The database clock decides |
## Notes
Needs STR-25.
A retry must return the same receipt as the first answer: keep each bid's own end time and whether it extended the auction (BUG-85).
