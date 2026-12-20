# BUG-64: The listing rules read the database clock directly

Severity: low
Category: prd

Found by: .pod/reports/STR-11-review-20261220T035016Z.md, finding G

- FastAPI rule 13 names `auctions.clock.db_now`, but `api/app/listings/rules.py:49` reads the database clock itself, because `clock.py` arrives with STR-14. The result is the same.

Fix: once STR-14 has merged, call `db_now` there.
