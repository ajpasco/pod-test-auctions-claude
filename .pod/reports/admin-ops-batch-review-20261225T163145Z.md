role: batch-review
story: admin-ops
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-25T16:31:46Z
finished: 2026-12-25T16:40:15Z
exit: 0
tokens: input=50 cached=4092650 cache_write=311066 output=48085
turns: 78
cost_usd: 7.72
verdict: pass
commits:
tests:
screenshots:
---
Batch review of batch "admin-ops": STR-49 (suspend and restore accounts), STR-50 (remove an abusive rating, with BUG-248's count), STR-52 (daily backups and the monthly restore test), STR-53 (auction proof tests, with BUG-241) and BUG-111.

I read the diff file, the trusted stories, rules, PRD and spec, and each story's build, review, QA and CI reports. I also read the worktree code the diff relies on. This role is read-only, so I ran no tests and no git; every statement comes from reading.

Verdict: pass. There is no critical or high `fix` finding and no invalid locked-test change. One finding goes to the founder, two `fix` findings (one medium, one low) go to the backlog, and seven are set aside.

Passed
- Tests before code: d0d2912 before 052d47c (BUG-111), 7dbf59e before bb26b0e (STR-52), 5bad4e6 before 910e743 (STR-49), 8c5490d before f6d08bf (STR-53), b5d1f11 before 1753b00 (STR-50).
- Cross-account access: none found.
  - Every new endpoint sits behind `require_admin`, which also refuses a suspended admin (`api/app/dependencies.py:80-85`), so a suspended admin cannot restore themselves.
  - Writers' names come only from the admin endpoint, and the profile page asks for them only for an admin who is not suspended.
  - The account search sends its term in a POST body.
  - The BUG-248 filter needs both `rated_id` and the order's `seller_id` to match, so the shared "Deleted user" row mixes nothing in.
- Cross-story merges:
  - `api/app/admin/actions.py` and `errors.py` (STR-49 and STR-50) fit together and match the `admin_actions` check constraints.
  - `ReasonDialog`'s new `kind` defaults to danger, so STR-48's and STR-50's dialogs are unchanged.
  - Suspension and bidding take locks in the same order: account, then auction.
- Kit and config: no kit, rule, agent-config, `.github/`, `release.config`, `checks/`, `pod.config` or `Full tests on:` change. The diff does not add "Re-rate every open bug."
- Leftovers: no debug code or secrets. The three files under `proof/results/auctions/` are the published runs, failures included, as STR-53 asks. Each file outside a story's `Files:` has its reason in the build report.
- Bug ratings: BUG-258 to BUG-266 are all within `guides/defects.md`. BUG-266 has failed CI by chance once, so one more failure makes it high, deploy.

Test-change rulings
test-change: 84ba7ca valid. `alerts` now counts `app.ops` error lines only, and the sweep test compares only sweep, `back_up` and `test_restore`. Passing it as written would need bidding to stop reporting a job it could not queue, or the sweep to stop sending the sale's emails.
test-change: 818311c valid. `empty_tables` seeds one passed backup and one passed restore test. No assertion changes. Passing as written would need the sweep to start no backup on a database that has none, which breaks STR-52's first line.
test-change: fc952b5 valid. Additions only: `no_runs` empties `ops_runs` for `tests/ops/`. Nothing skips or deselects.
test-change: 8c5490d valid. Additions only to STR-35's `test_log_scripts.py`: four BUG-241 cases.
test-change: 0849c34 valid. The old check timed the answers, not the sending. The new one is stricter about the sending, and no app code can be relied on to answer 200 bids within 250 ms of the end.
test-change: 0f321eb valid. Only the proof's own schedule changes; the assertion is the same.
test-change: 441b98e valid. The test's own session expired its objects after a rollback. Every assertion is the same.
test-change: 4d43c4b valid. Priya's `rating_count` goes from 1 to 0, following the founder's 2026-12-21 decision and REQ-9 AC2. Code that gives 1 breaks that requirement.

Findings

1. STR-52. `api/alembic/versions/0006_ops_runs_overdue_reported.py`, `api/app/db/models.py:105-106`, `api/app/ops/backup.py:70-73` and `:88`, with `release:69-71` and `docs/deploy.md:111-117`.
Problem: the release that carries migration 0006 cannot take its own pre-release backup against a database still at 0005.
- `./release` runs `bin/backup` from the release computer's checkout, before the merge and before the migrations of "Later deploys" step 2.
- The new model has `ops_runs.overdue_reported_at`, so `back_up` inserts and selects `OpsRun` with a column the database does not have yet.
- The backup then fails, and `./release` stops with "backup failed; pull request not merged".
- The same holds for any later migration on `ops_runs`.
- `docs/spec.md:339` does not list the new column.
Label: founder
Reason: it is a migration finding, so it is never set aside. It needs a deployed database at 0005 or older. No release report exists and README says no host is chosen, so 0006 should ship with the first deploy on an empty database. If it does happen, the way out is to run `alembic upgrade app@head` by hand before `./release`; the change only adds a column. A standing fix is a line in `docs/deploy.md`, or a rule that a column `bin/backup` uses ships one release before the code that needs it.
Likely: 5-10%
Severity: high
Category: deploy

2. STR-52, with BUG-23. `docs/deploy.md:180` and `:62`, `api/app/ops/due.py:15-18`, `api/app/ops/backup.py:99`, `api/app/ops/restore_test.py:101-110`.
Problem: the runbook now says of the backup and restore alerts "Each one is sent once for each time it happens". That is not true with the documented Sentry rule.
- The only rule emails "when a new issue is created" (`docs/deploy.md:62`).
- Every new alert has fixed wording, so a second overdue spell, a second "a backup failed" and a second failed restore month join the first issue and email nobody.
- STR-52's review set this aside at 25% (finding 2), and BUG-23 is medium.
- Together they now carry the story's fourth line: after the first alert of each kind, the team is never told again that backups stopped.
Label: fix
Reason: the sentence is wrong today, and a first alert of each kind is likely during setup (a missing `pg_dump`, or a database user that cannot create databases). The fix is one line in step 3 of `docs/deploy.md`, which is in STR-52's Files: also email when a resolved issue returns or is seen again. Until then, correct line 180. This does not block. Keep it under BUG-23 and fix it before the first deploy.
Likely: 100% that the sentence is wrong; about 30% that a second spell comes in the pilot
Severity: medium
Category: prd

3. STR-52 and STR-53. `proof/support/api.Dockerfile:2-9`, `proof/compose.yaml:116-119`, `api/app/ops/backup.py:92-100`.
Problem: the proof setup's worker image has no `pg_dump` or `pg_restore`, and since STR-52 the worker starts a backup on its first sweep.
- In the merged batch the proof worker fails a backup every minute, and the first failure is an error to the Sentry stand-in.
- That contradicts `docs/spec.md:107` and the "production-like" claim in `proof/README.md`.
- The two stories were built side by side, so no review saw it.
- No proof run exists at the batch head: the newest published pass is at 0f321eb, before STR-52, STR-49 and STR-50 merged.
Label: fix
Reason: `python:3.14-slim` has no PostgreSQL client, and `backup.is_due` is true on an empty `ops_runs`. No proof check reads it, so the four proofs should still pass, but the published output comes from a setup with a failing worker task. Fix: install PostgreSQL 19's client tools in `api.Dockerfile`, then run and publish `proof/run auctions` at the batch head. STR-56 needs the tools anyway. It can join BUG-261.
Likely: 90%
Severity: low
Category: prd

4. STR-52. `api/app/ops/restore_test.py:32` and `:170-186`, against `docs/spec.md:134`.
Problem: the spec says the monthly test "checks every auction log". The code checks only sold and unsold auctions, so a broken chain on a live, scheduled or cancelled lot passes.
Label: set aside
Reason: the approved story says "every closed auction's log", and `log.checks.check` handles closed logs only. REQ-17 AC9 (D-19 c) asks for the other chains in the published proof, which is STR-56. A dump restores whole or fails, so the gap is small.
Likely: 35% that the spec means all auctions
Severity: low
Category: prd

5. STR-48 and STR-49. `api/app/admin/accounts.py:60-69`, against `api/app/admin/listings.py:84-98`.
Problem: a suspension cancels Scheduled listings through the same `cancelling.cancel`, so the public log says an admin removed them. Unlike a removal, the seller gets no "listing removed" email, and no admin log line names the listing.
Label: set aside
Reason: REQ-11 AC6 asks for neither, and STR-49's test expects exactly one admin entry. Scheduled lots have no bidders. The founder may want the email; it is a PRD choice.
Likely: 20%
Severity: low
Category: prd

6. STR-48, STR-49 and STR-50. `api/app/admin/accounts.py:114-123` and `api/app/admin/listings.py:130-138`; `web/e2e/admin-accounts.spec.ts:20-40` and `web/e2e/admin-ratings.spec.ts:17-22`.
Problem: the same logic is written more than once.
- The LIKE escaping is written twice.
- The page arithmetic is written four times: accounts, ratings, listings and log.
- Both new e2e specs carry their own `sql` and `checkScreens` helpers.
Label: set aside
Reason: the copies agree today and each is a few lines. Sharing them is taste.
Likely: 100% that they exist; harm low
Severity: low
Category: prd

7. STR-49. `web/components/reason-dialog/reason-dialog.tsx` (whole file) and STR-49's new web files.
Problem: the shared dialog was rewritten in double quotes with semicolons. STR-50's files, written the same day, use the project's single quotes without semicolons.
Label: set aside
Reason: no lint rule enforces either, and behaviour is unchanged. Taste, as STR-49's review found.
Likely: 100%
Severity: low
Category: prd

8. STR-49. `web/e2e/admin-accounts.spec.ts`.
Problem: STR-49's review could not tell whether this spec is in the `Tests:` commit 5bad4e6 or the build commit 910e743. I cannot run git either, so it is still open.
Label: set aside
Reason: the tests exist and pass. If the spec is in 910e743, CI does not lock it. The orchestrator can check with `git show --stat 5bad4e6`.
Likely: 60%
Severity: low
Category: test

9. STR-49. `api/app/admin/accounts.py:60-68` and `:86-92`.
Problem: two concurrency gaps in suspension.
- The Scheduled read takes no lock (BUG-259).
- `_locked` takes a full `FOR UPDATE`, which can deadlock with a listing removal for the same seller.
Label: set aside
Reason: both need two actions within milliseconds, nothing is lost and a retry works. The other three stories add no new path to either.
Likely: 3%
Severity: low
Category: prd

10. STR-52. `api/app/ops/backup.py:46-58` and `:76-84`, `api/app/ops/restore_test.py:101-105`.
Problem: a failed backup is retried every minute with a full dump, and an unexpected error leaves a run with no result.
Label: set aside
Reason: as STR-52's review found, the story asks for "the next sweep tries again", a dump is under 100 MB, and the overdue alert still fires. Finding 3 above makes the retry certain only in the proof setup.
Likely: 15%
Severity: low
Category: prd

Already filed and rated within the guide, no change: BUG-260 (medium, brought in by BUG-111's fix), BUG-263 (medium), BUG-258, BUG-259, BUG-261, BUG-262, BUG-264, BUG-265 and BUG-266 (low).
