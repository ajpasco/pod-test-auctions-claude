# BUG-17: An address Postmark blocks is retried and reported forever

Severity: medium
Category: prd

Found by: .pod/reports/STR-4-review-20261219T192056Z.md, finding 3

- Each such row fails about 22 times a day, with one Sentry event each time: about 650 a month. Eight rows would use up the plan's 5,000 monthly errors, and real alerts could then be lost.
- See `api/app/tasks.py:54-58` and `api/app/notify/due.py:24-28`.

Fix: report each refused row once, as `stuck_reported_at` does for lost results. Retrying can continue, as the story asks.

From .pod/reports/foundation-batch-review-20261219T211628Z.md, finding 12: a failed heartbeat (`api/app/worker.py:36`) also reports every 10 seconds. Fix it with this bug and BUG-19, reporting once per outage.

From .pod/reports/members-batch-review-20261220T000604Z.md, finding 1: invites and confirmation emails now exist, so this can happen.

- Any 4xx answer from Postmark is retried, reported when the job fails, and started again by the next sweep.
- A confirmation row never ends, and each **Send again** adds another, up to 5 an hour. About 11 rows, from two hours of **Send again**, would pass the plan's 5,000 errors a month.
- An invite to such an address is retried for 7 days. The loose email pattern (BUG-30) lets malformed addresses through.
- See `api/app/accounts/email_confirmation.py:22-37` and `api/app/notify/postmark.py:57`.

Also stop retrying a confirmation once its link has expired. Fix it before the first release.
