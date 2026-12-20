# BUG-77: Password reset requests have no limit by address, and the queue's opening is not timed on a real host

Severity: low
Category: core-flow
Workaround: limit requests to this address at the host's proxy. A delayed email is sent by the next sweep.

Found by: .pod/reports/selling-batch-review-20261220T115427Z.md, finding 3

Accepted by the founder for now on 2026-12-20 (quoted in `docs/prd.md`). Both parts are due before the first release.

- Since BUG-72, every reset request holds its answer for half a second, runs three commits and takes a connection from the queue's pool (`api/app/routers/password_resets.py:21-26` and `:38-61`). Nothing limits requests by address, and the same pool queues sign-up, invite and photo jobs.
- A reset request that has to open the queue gives up 0.4 seconds after it arrived (`api/app/tasks.py:46-50`). On a host where opening takes longer, the email waits for the sweep and Sentry gets "a job was not queued". This repeats until another kind of job opens the queue.
- It is read from the code. No real host was timed.

Fix, before the first release:

- Name a limit by address for this endpoint, set at the host's proxy, in `docs/deploy.md`.
- Time the queue's opening on the real host against the 0.4 seconds, and raise the cut-off or open the queue at start if it is too short.
