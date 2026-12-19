# BUG-19: An email whose text cannot be written is reported to Sentry every minute, without end

Severity: medium
Category: prd

Found by: .pod/reports/STR-4-qa-20261219T192459Z.md, defect 1

- Steps: commit a row of a kind whose `write` raises an error, and leave the worker running.
- Expected: the fault is reported without using up the error allowance.
- Actual: 14 Sentry events for one row in about 13 minutes, one at each sweep. At that rate one row makes 1,440 a day and passes the plan's 5,000 errors a month in under 4 days. Real alerts could then be lost.
- Related: BUG-17 is the same harm for refused addresses, at about 22 a day. One fix could cover both.
