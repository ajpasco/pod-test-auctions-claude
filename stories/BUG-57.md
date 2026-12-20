# BUG-57: Calls to photo storage set no time limit

Severity: low
Category: prd

Found by: .pod/reports/STR-10-review-20261220T025924Z.md, finding 7

- The storage client uses its default of 60 seconds for each connect or read, with retries (`api/app/storage.py:34`).
- If storage accepts calls but hangs, removing a photo holds a database connection and a row lock for that time, and one stuck photo check delays every email. Opening and closing auctions run in a separate loop and continue.
- It is read from the code, not reproduced.

Fix: set short `connect_timeout` and `read_timeout` values and fewer retries.
