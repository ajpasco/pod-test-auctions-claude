# BUG-58: The log's lock check leaves a savepoint open and adds statements under the lock

Severity: low
Category: core-flow
Workaround: update the auction's row before adding entries; the check then skips the savepoint.

Found by: .pod/reports/BUG-22-review-20261220T031358Z.md, finding 1

- When the auction is locked but not yet written, `entries.add` takes the lock again inside a savepoint and rolls back to it (`api/app/log/entries.py:45`). SQLAlchemy never releases that savepoint, so each such entry leaves one open until commit.
- It also runs four more short statements while the auction is locked. A bid adds one or two entries.
- It is read from the code and not measured.

Fix: measure it in STR-24's parallel test and in STR-32. Release the savepoint if it matters.

Measured in STR-24 with 100 bids at once: the check's median is 0.33 ms and its 95th percentile 0.47 ms, 1% of the time (.pod/reports/STR-24-qa-20261220T160956Z.md). A bid writes the auction's row first, so it skips the savepoint; with the savepoint the build measured 1.6 ms. It does not matter for bids. Measure closing in STR-32.
