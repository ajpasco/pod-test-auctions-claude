# BUG-23: Each alert emails the team once, ever

Severity: medium
Category: prd

Found by: .pod/reports/foundation-batch-review-20261219T211628Z.md, finding 1

- The only Sentry rule in `docs/deploy.md:62` emails the team "when a new issue is created". Every alert has fixed wording: worker not seen, email outcome unknown, heartbeat failed, loop step failed. Sentry groups repeats into the first issue, so the second worker stop or the second lost email emails nobody, resolved or not.
- REQ-16 AC9 asks for alerts within 5 minutes.
- See also `api/app/ops/health.py:68`, `api/app/notify/due.py:48` and `api/app/worker.py:36, 57`.
- The runbook's uptime checker still covers a stopped worker.

Fix: add a second trigger to the runbook's rule, for an issue that returns after being resolved or is seen again after an hour. Or give each outage or row its own fingerprint.

Seen again in STR-52's review (.pod/reports/STR-52-review-20261225T121424Z.md, finding 2, set aside, 2026-12-25): the new backup and restore alerts have fixed wording too (`api/app/ops/due.py:15-18`), so a second overdue spell or a second failed restore month joins the first issue and emails no one. `docs/deploy.md:180` says "Each one is sent once for each time it happens", which holds only once this bug is fixed. The reviewer's fix is the same: add "the issue changes state from resolved to unresolved" to step 3 of `docs/deploy.md`.

Batch review of admin-ops (.pod/reports/admin-ops-batch-review-20261225T163145Z.md, finding 2, medium, fix, 2026-12-25): STR-52 made `docs/deploy.md:180` say of the backup and restore alerts "Each one is sent once for each time it happens", which is wrong while this bug is open. A first alert of each kind is likely during setup (a missing `pg_dump`, or a database user that cannot create databases); about 30% that a second spell comes in the pilot. Fix before the first deploy: the one-line Sentry rule change in step 3 of `docs/deploy.md`; until then, correct line 180.

Opus 5.6 for the founder (2026-12-25, msg_317cd3e697de): "Put BUG-267 and BUG-23 on the before-release list. Neither holds batch 13."
