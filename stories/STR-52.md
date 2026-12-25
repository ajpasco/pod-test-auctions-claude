# STR-52: Daily backups and a monthly restore test
Requirements: REQ-16
Visible: no
Product: no
Files: api/app/ops/backup.py, api/app/ops/restore_test.py, api/app/ops/due.py, api/app/storage.py, api/app/tasks.py, api/tests/ops/**, bin/backup, docs/deploy.md, README.md
## What
- The worker writes a database dump to the private bucket when the newest is 24 hours old, and keeps the latest 30.
- When the last passed restore test is 30 days old, it restores the latest dump into a temporary database, checks every closed auction's log and drops it.
- Both run from the sweep, so a worker that was down catches up.
- The team is alerted when the newest backup is over 26 hours old or the last passed restore test is over 35 days old.
- `docs/deploy.md` gives the steps to restore by hand.
## Out of scope
Recovery to a point in time, which the founder's database service may add. The published proof is STR-56.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Newest backup is 24 hours old | works | One new dump, recorded in `ops_runs` |
| 31 backups | edge | The oldest is deleted, and no other file in the bucket |
| Storage is down | fails properly | The run is marked failed, older dumps stay, and the next sweep tries again |
| Restore test on a good dump | works | Every auction passes, and the temporary database is gone |
| Dump with a tampered auction, and a cut-off dump | fails properly | The test fails, an alert is raised, and the temporary database is gone |
| Two workers sweep together | edge | One backup |
| 26 hours with no backup | fails properly | One alert |
| The dump's name, logs and alert | edge | No database password |
| `bin/backup` from another computer | works | It waits, then names the stored file |
## Notes
Needs STR-33.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Local only (the founder's batch 13 answer, Opus 5.6, for the founder, msg_50034da6a6de): "STR-52 stays local. Anything that needs a host waits for the founder."

Open bugs to fix in this story: none. The open bugs that name `README.md`, `docs/deploy.md`, `api/app/tasks.py` or `api/app/storage.py` are about other parts of those files: emails, photos, invites and deploy steps (checked 2026-12-25).
