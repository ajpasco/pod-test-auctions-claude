# BUG-59: No test covers `FOR NO KEY UPDATE` in the log's lock check

Severity: low
Category: test

Found by: .pod/reports/BUG-22-review-20261220T031358Z.md, finding 2

- BUG-22's test has 12 cases, but not `FOR NO KEY UPDATE`, which STR-12's QA listed. A trial in SQL showed that the check refuses it.

Fix: add the case to `api/tests/log/test_chain.py`, with `Test-change:` and `Why:` lines.
