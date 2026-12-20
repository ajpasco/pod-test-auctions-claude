# BUG-22: The log's lock check accepts a weaker lock on the auction

Severity: low
Category: core-flow
Workaround: lock the auction with `with_for_update()` before any other write.
Status: fixed

Found by: .pod/reports/STR-12-qa-20261219T203358Z.md and .pod/reports/STR-12-review-20261219T203138Z.md, finding 1

- Steps: in one transaction, run `SELECT ... FOR SHARE` or `FOR KEY SHARE` on the auction, or only insert an `auction_bidders` row. Then call `entries.add`.
- Expected: refused, as the story's matrix says.
- Actual: accepted. The primary key still refuses a duplicate sequence, so the chain cannot fork. Nothing in the app calls `add` yet.
- See `api/app/log/entries.py:19`. Settle it before STR-14 and STR-24 write real entries.

Also, from .pod/reports/foundation-batch-review-20261219T211628Z.md, finding 8: the check can refuse a caller that does hold the lock. If a caller locks the row and then updates it inside a savepoint, the new row version carries the savepoint's number, and `add` raises `LockNotHeld`. A valid bid would then get a 500. Workaround: do not write the auction's row inside a savepoint before adding the entry.

Fixed in pull request #25 (3961f08).
