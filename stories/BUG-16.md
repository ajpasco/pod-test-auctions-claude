# BUG-16: A lasting email refusal reaches Sentry only after about 65 minutes

Severity: medium
Category: prd

Found by: .pod/reports/STR-4-review-20261219T192056Z.md, finding 2

- Procrastinate logs each retried failure at the info level, and only error lines go to Sentry. With a wrong Postmark token, no email goes out for an hour and no one is told.
- REQ-16 AC9 wants error alerts within 5 minutes.

Fix: log one error for a row that is still refused after a few minutes.
