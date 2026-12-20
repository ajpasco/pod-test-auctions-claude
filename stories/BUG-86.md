# BUG-86: A bid on a cancelled lot is told "This auction has ended."

Severity: low
Category: prd

Found by: .pod/reports/STR-24-review-20261220T160458Z.md, findings 3 and 4

- The PRD gives no text for a bid on a cancelled lot, so the API uses the ended message (`api/app/auctions/errors.py:32`). The bid is refused correctly. The founder decides whether to word it differently.
- `api/app/schemas/bids.py:13` turns an unreadable amount into 0 instead of raising, which rule 26 of `rules/fastapi.md` does not allow for. 0 is never accepted as a bid, so the person still gets the lot's range.

Fix: give cancelled lots their own message if the founder wants one, before STR-23 builds cancelling. Handle the unreadable amount as rule 26 says.
