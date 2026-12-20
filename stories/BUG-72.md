# BUG-72: Asking for a password reset shows by its timing whether an email has an account

Severity: critical
Category: security
Status: fixed

Found by: .pod/reports/selling-batch-review-20261220T053425Z.md, finding 1; .pod/reports/STR-5-review-20261220T023431Z.md, finding 1; measured in .pod/reports/STR-5-qa-20261220T023835Z.md

- Steps: ask for a reset link many times for an email with an account and for one without, and compare how long the answers take.
- Expected: no difference. REQ-1 AC4 hides whether an email has an account, and STR-3 already gives sign-in "similar timing".
- Actual: medians of 8.1 ms for a known email and 4.9 ms for an unknown one, and 4.2 and 3.2 ms past the 5-link limit. An unknown email costs one lookup. A known one also counts the request, saves a link and a notification, and queues a job (`api/app/accounts/password_reset.py:21-39`). Unknown emails have no limit, so anyone can repeat it.
- If queueing fails after the save, only a known email gets an error. When the queue cannot open, only a known email waits up to 30 seconds first (`api/app/routers/password_resets.py:22-24`, `api/app/tasks.py:40-45`).

Fix:

- Hold every answer from this endpoint to one minimum time, counted from the start of the request. It must also hold when the queue is slow to open, for example by queueing the email after the answer.
- After the commit, catch a failed `tasks.start`, log it and give the usual answer. The sweep sends the email.
- Add a timing test like the one STR-3 has in `api/tests/accounts/test_sign_in.py:144`, and a test for a queue that fails.
- `api/tests/accounts/test_password_reset.py` is locked by STR-5. Only adding tests needs `Test-change: STR-5 <reason>` and `Why:`.

## Notes

2026-12-20, after two rounds, asked whether to run one more round with the finish line below, or accept the bug for now and fix it before the first release:

> Fix it now, in this batch.

What is left, from .pod/reports/BUG-72-review-20261220T073102Z.md, finding 1: requests sent during the half second still show whether the email has an account, because a known email costs the server more work. The fix report measured 99 to 100% on one computer.

Fix for round 3: make the request's database and queue work match for known, past-limit and unknown emails. One way is to run matching statements for the other two and roll them back. Keep the half second. Add a test that all three run the same number of statements and commits.

Finish line:

- With a healthy database and queue, neither the answer, nor a request sent right after it, nor requests sent during it pick out a known or past-limit email clearly more often than chance. QA measures all three.
- Not covered: a difference that needs a flood of requests, or a database or queue that is failing or not replying (finding 2 of the same review). The founder had not accepted it when this line was written. See the correction at the end.
- No row is saved for an unknown email, as `api/tests/accounts/test_password_reset.py` already checks. If matching work cannot be done without one, hand back `blocked`.

Round 4, from .pod/reports/BUG-72-review-20261220T083042Z.md, finding 1: the DELETE of an unwanted job (`api/app/tasks.py:91-94`) reads the whole jobs table, and only for unknown and past-limit emails. The table grows every day.

- Add `AND status = 'todo'` to that DELETE, so that Procrastinate's index on waiting jobs applies.
- Add a test that the DELETE uses an index when the table holds many finished jobs.

For QA's measurements against the finish line:

- Put about 50,000 finished jobs in the table first.
- A result well below 50% is a leak too. Say how many comparisons each figure rests on.
- Leave at least 7 seconds between rounds, so that one round's email is not sent during the next.
- Also time requests 1 to 6 seconds after asking, when the worker sends the email. That is for the founder to know and is not part of the finish line.

QA's second run hit its 120 minute limit and wrote no report (.pod/reports/BUG-72-qa-20261220T084911Z.md). Its scripts and data are in `.pod/screenshots/BUG-72/timing/`, untracked. The app code has not changed since.

- `main.jsonl` is a finished run: 780 rounds over 100 minutes, with the finished jobs in the table. `confirm.jsonl` is an unfinished second run of one measure, requests to `/version` during the wait: 114 rounds.
- Judge for yourself whether that data can be used, and say so in the report. Repeat only what you need.
- Keep all new timing runs under 50 minutes together, and start writing the report by minute 80.
- With about 60 comparisons, a few will fall outside their 95% range by chance. Re-test any that does in a fresh run before calling it a leak, and give both results.

Fixed by the pull request from `story/BUG-72`. QA met the finish line on one computer, with 50,000 finished jobs (.pod/reports/BUG-72-qa-20261220T105036Z.md). No real network was tested.

2026-12-20, the founder's correction. The notes above had listed finding 2 as accepted under "Fix it now", which it was not:

> One correction: my 'Fix it now' was about the timing leak only. On the other leaks rated for the founder, I take your recommendation.

So these are accepted for this batch by that answer, as recommended, and BUG-76 holds what is due before the first release:

- .pod/reports/BUG-72-review-20261220T073102Z.md, finding 2: floods, and a failing database or queue
- .pod/reports/selling-batch-review-20261220T115427Z.md, finding 2: the reset email sent 1 to 6 seconds later
