# STR-24: Accept bids
Requirements: REQ-3, REQ-4, REQ-10, REQ-11, REQ-12, REQ-16
Visible: no
Product: no
Files: api/app/routers/bids.py, api/app/auctions/bidding.py, api/app/auctions/errors.py, api/app/auctions/clock.py, api/app/seed/bids.py, api/tests/auctions/test_bidding.py, api/tests/auctions/test_bidding_parallel.py
## What
- The API takes a maximum bid on a live lot and answers with a receipt: bid number, code, the bidder's maximum, the public price, leading or outbid, and the end time.
- One transaction locks the auction, reads the database clock, checks the rules, saves the bid, its sealed log entry and the new price, and sends the live notice.
- Each bidder gets a number in that auction, starting at 1. No name or account reaches the log.
- A repeated client token returns the first receipt. Each account can place 20 bids in any 60 seconds.
- When the lowest maximum allowed next is above $1,000,000, the refusal says "Bidding has reached the $1,000,000 limit, so no higher bid is possible." A leader whose own maximum is $1,000,000 gets "Your maximum is already $1,000,000, the highest allowed."
- Sample data gives lot 1308 its 47 bids at $128,500, with a hidden $129,000 leader, and bids to the other live lots.
## Out of scope
The bid form (STR-25), extensions (STR-27), closing (STR-32) and the outbid email (STR-41).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| $131,000 on lot 1308 | works | Leads at $129,500 with bid 48 |
| $129,000 on lot 1308 | edge | Accepted but outbid; the earlier bidder leads at $129,000 |
| First bid equal to the starting price, and one cent below | edge | Accepted at the starting price; refused |
| Below the minimum, above $1,000,000, or with 3 decimals | fails properly | Refused with the lot's range; no row and no log entry |
| Leader raises, and leader sends the same or a lower maximum | edge | The first is accepted; the others are refused |
| The same client token twice, and twice at once | edge | One bid and one receipt |
| The seller, a visitor, and an unconfirmed or suspended account call the API | fails properly | Each refused with its message, nothing added to the log |
| Bid on a scheduled, closed or cancelled lot, or after the end by the database clock | fails properly | Refused; after the end it says "This auction has ended." |
| 21 bids in 60 seconds, then a retry of an accepted one | edge | The 21st gets the PRD's message; the retry gets its receipt |
| 20 bids late in one minute, then one early in the next | edge | Refused until the oldest of the 20 is 60 seconds old |
| A price of $999,900, and a leader whose maximum is $1,000,000 bidding again | fails properly | Each refused with its own message above; no row and no log entry |
| 100 bids from 20 accounts at once | edge | Unbroken log, right leader and price, none lost |
| Read the bid's log entry, the server log and the live notice | edge | The maximum is in none of them |
## Notes
Needs STR-13 and STR-14.
Count bids with a counter of their own. Leave `api/app/accounts/rate_limits.py` as it is: password resets use it, and BUG-72 depends on their timing. The rest of BUG-28 stays open.
The price rule does not change for the $1,000,000 limit (BUG-29).
Measure the log's lock check in the parallel test and report the result (BUG-58).
Sample history uses the same functions with a sample clock that only local mode allows.
