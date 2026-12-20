# BUG-73: Loading the sample data stores 39 photo files every time, which slows the tests

Severity: low
Category: test
Status: fixed

Found by: .pod/reports/selling-batch-review-20261220T053425Z.md, finding 11

- `api/app/seed/listings.py:191` and `:244-249` store 39 photo files on every load, each through a new storage client (`api/app/storage.py:26-28`).
- Thirteen browser test files load the sample data, several before each test, so the run gets slower with each story. On GitHub the browser tests took 5 minutes for 97 tests before STR-14 and 12 minutes for 104 after it. Part of that was a slow machine.

Fix: use one storage client for the whole load, and store the files only when they are missing.

The test job on GitHub took 20 to 21 minutes on pull requests #28 and #29, and 15 to 18 minutes in the five full runs after them. The seven runs before took 9 to 20. The slowdown is real but noisy, so measure it.

The founder put this first in batch 4.

Measure before and after the fix, on the same computer with nothing else heavy running, and put the numbers in the report:

- One load of the sample data into an empty database, and one into a database that already has it: five runs each, with the median.
- All the browser tests, once before and once after.

The photos must still show when the stand-in for R2 has lost its files, as the comment in `load` says. Test that case.

Fixed by the pull request from `story/BUG-73`. QA measured one load at 0.47 to 0.58 seconds, from 2.49 to 2.55 before, and all the browser tests at 230 seconds, from 368, on one computer (.pod/reports/BUG-73-qa-20261220T141112Z.md). GitHub was not measured. The load stores 48 files, not 39.
