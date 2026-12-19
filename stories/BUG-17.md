# BUG-17: An address Postmark blocks is retried and reported forever

Severity: medium
Category: prd

Found by: .pod/reports/STR-4-review-20261219T192056Z.md, finding 3

- Each such row fails about 22 times a day, with one Sentry event each time: about 650 a month. Eight rows would use up the plan's 5,000 monthly errors, and real alerts could then be lost.
- See `api/app/tasks.py:54-58` and `api/app/notify/due.py:24-28`.

Fix: report each refused row once, as `stuck_reported_at` does for lost results. Retrying can continue, as the story asks.

From .pod/reports/foundation-batch-review-20261219T211628Z.md, finding 12: a failed heartbeat (`api/app/worker.py:36`) also reports every 10 seconds. Fix it with this bug and BUG-19, reporting once per outage.
