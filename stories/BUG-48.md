# BUG-48: One failed opening keeps the job queue shut until the API restarts

Severity: medium
Category: core-flow
Workaround: sign in with the email and password just typed; restart the API.
Status: fixed

Found by: .pod/reports/STR-4-review-20261219T192056Z.md, finding 4, and .pod/reports/members-batch-review-20261220T000604Z.md, finding 5

- If the queue's connections cannot open within 30 seconds, the pool closes for good but the connector keeps it (`api/app/tasks.py:39`). Every later `tasks.start` in that API process then fails.
- Every invite and sign-up in that process would then be saved but reported as failed, with no session, and a retry shows the expired-invite page (BUG-31, BUG-36). The worker's sweep still sends the emails.
- It needs the database to fail, or run out of connections, at that process's first job. It is read from the code, not reproduced.

Fix: call `app.close_async()` when opening fails, then raise again, so the next job opens it afresh. Do it before STR-5.

Fixed in pull request #21 (d8be817).
