# BUG-74: The job queue's failure reports are wrong in two rare cases

Severity: low
Category: core-flow
Workaround: ignore the alert; the email is still sent.

Found by: .pod/reports/BUG-72-review-20261220T083042Z.md, findings 3 and 4

- If the sweep queues the same job in the few milliseconds between the commit and the queueing, Sentry gets "a job was not queued" although it was (`api/app/tasks.py:73-76` with `89-94`).
- If the queue fails for a job that nobody wants, the code logs a warning and does not report to Sentry (`api/app/tasks.py:98-101`). Rule 26 of `rules/fastapi.md` asks for a report. Nothing is lost.

Fix: treat an insert refused as a duplicate as queued. For the second, report the failure once for any email, and change the locked test that expects one error for two emails.
