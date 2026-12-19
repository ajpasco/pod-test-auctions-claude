# BUG-22: The log's lock check accepts a weaker lock on the auction

Severity: low
Category: core-flow
Workaround: lock the auction with `with_for_update()` before any other write.

Found by: .pod/reports/STR-12-qa-20261219T203358Z.md and .pod/reports/STR-12-review-20261219T203138Z.md, finding 1

- Steps: in one transaction, run `SELECT ... FOR SHARE` or `FOR KEY SHARE` on the auction, or only insert an `auction_bidders` row. Then call `entries.add`.
- Expected: refused, as the story's matrix says.
- Actual: accepted. The primary key still refuses a duplicate sequence, so the chain cannot fork. Nothing in the app calls `add` yet.
- See `api/app/log/entries.py:19`. Settle it before STR-14 and STR-24 write real entries.
