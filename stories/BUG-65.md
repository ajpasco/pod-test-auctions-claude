# BUG-65: The check that a visitor's search misses a draft cannot fail yet

Severity: low
Category: test

Found by: .pod/reports/STR-11-review-20261220T035016Z.md, finding D

- `api/tests/listings/test_drafts.py:288` asks `/api/lots`, which still answers 501, so it passes whatever the code does. The same test does check that the draft has no lot number, publish time or auction.

Fix: STR-15, STR-16 and STR-19 test drafts against the real pages. Remove or update this check once they exist.
