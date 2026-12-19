# BUG-23: Each alert emails the team once, ever

Severity: medium
Category: prd

Found by: .pod/reports/foundation-batch-review-20261219T211628Z.md, finding 1

- The only Sentry rule in `docs/deploy.md:62` emails the team "when a new issue is created". Every alert has fixed wording: worker not seen, email outcome unknown, heartbeat failed, loop step failed. Sentry groups repeats into the first issue, so the second worker stop or the second lost email emails nobody, resolved or not.
- REQ-16 AC9 asks for alerts within 5 minutes.
- See also `api/app/ops/health.py:68`, `api/app/notify/due.py:48` and `api/app/worker.py:36, 57`.
- The runbook's uptime checker still covers a stopped worker.

Fix: add a second trigger to the runbook's rule, for an issue that returns after being resolved or is seen again after an hour. Or give each outage or row its own fingerprint.
