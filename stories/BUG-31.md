# BUG-31: An invite can be sent after the admin is told it failed

Severity: low
Category: prd

Found by: .pod/reports/STR-6-review-20261219T220945Z.md, finding 2

- Steps: the invite is saved, then putting its email in the queue fails.
- Expected: the admin is told the truth about the invite.
- Actual: the admin sees "That didn't go through", but the sweep still sends the invite. Trying again sends a second. See `api/app/routers/admin_invites.py:21`.
- Unlikely: the queue uses the database that just saved the invite.

Fix: once the invite is saved, answer that it was sent, and leave a failed queueing to the sweep.

Also, from .pod/reports/STR-8-review-20261219T233113Z.md, finding 1: the same happens when someone joins (`api/app/routers/sign_up.py:26`). If queueing the confirmation email fails, the saved account is reported as failed and gets no session cookie. Workaround: sign in. The same fix covers it.

See also BUG-48, which would make this common. One fix covers the four callers: `api/app/routers/admin_invites.py:21`, `sign_up.py:26` and `email_confirmations.py:27, 40`.

Also, from .pod/reports/selling-batch-review-20261220T053425Z.md, finding 1: `api/app/routers/password_resets.py:24` is a fifth caller. There the failure also shows that an email has an account, so BUG-72 fixes that caller first.

Also, from .pod/reports/BUG-72-review-20261220T073102Z.md, finding 3: a password reset gives up on a slow queue after 0.4 seconds and closes the pool that the whole process shares (`api/app/tasks.py:46-50`). A sign-up or invite waiting on that opening then gets an error after its data is saved. It needs the process's first job to be a reset, a slow opening and another job at the same moment. Workaround: sign in with the email and password just typed.

Also, from .pod/reports/selling-batch-review-20261220T115427Z.md, finding 8: BUG-72 built this fix for password resets only. `start_or_leave` in `api/app/tasks.py` gives the usual answer and leaves a failed queueing to the sweep. Use it for the four callers above.
