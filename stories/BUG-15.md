# BUG-15: A refused email can wait up to 52 minutes after Postmark recovers

Severity: medium
Category: core-flow
Workaround: ask for a new link, which makes a new row and job.

Found by: .pod/reports/STR-4-review-20261219T192056Z.md, finding 1

- The waiting retry in `api/app/tasks.py:54-58` holds the queueing lock, so the minute sweep cannot start that row. The story says the sweep sends any row still waiting.
- Tries fall at 0, 5, 30, 155, 780 and 3,905 seconds. If refusals last past the 13-minute try, the next is at 65 minutes, after a reset link's 1 hour has ended.
- `api/tests/notify/test_sending.py:153` misses this: it retries through a new, empty queue.

Fix: cap the wait at about a minute, or let the sweep do the retrying. Test it with the refused job still queued.

Also, from .pod/reports/STR-5-review-20261220T023431Z.md: this now affects password resets. If Postmark refuses an email for more than about 13 minutes, the next try comes at 65 minutes, after the reset link has expired. Workaround: ask for a new link. Fix it before the first release.
