# BUG-57: Calls to photo storage set no time limit

Severity: low
Category: prd

Found by: .pod/reports/STR-10-review-20261220T025924Z.md, finding 7

- The storage client uses its default of 60 seconds for each connect or read, with retries (`api/app/storage.py:34`).
- If storage accepts calls but hangs, removing a photo holds a database connection and a row lock for that time, and one stuck photo check delays every email. Opening and closing auctions run in a separate loop and continue.
- It is read from the code, not reproduced.

Fix: set short `connect_timeout` and `read_timeout` values and fewer retries.

Also, from .pod/reports/selling-batch-review-20261220T053425Z.md, finding 7: BUG-52, BUG-54 and BUG-57 matter more together. The check task has no limit on tries, and it runs in the process that opens auctions and sends emails. Fix BUG-52 and BUG-54 before the first release, and stop retrying a photo after a set number of failures.
