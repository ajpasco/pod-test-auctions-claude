# BUG-73: Loading the sample data stores 39 photo files every time, which slows the tests

Severity: low
Category: test

Found by: .pod/reports/selling-batch-review-20261220T053425Z.md, finding 11

- `api/app/seed/listings.py:191` and `:244-249` store 39 photo files on every load, each through a new storage client (`api/app/storage.py:26-28`).
- Thirteen browser test files load the sample data, several before each test, so the run gets slower with each story. On GitHub the browser tests took 5 minutes for 97 tests before STR-14 and 12 minutes for 104 after it. Part of that was a slow machine.

Fix: use one storage client for the whole load, and store the files only when they are missing.

The test job on GitHub took 20 to 21 minutes on both pull requests since STR-14 (#28 and #29), and 7 to 16 before it in this batch. Do it first in the next batch.
