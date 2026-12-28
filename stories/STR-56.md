# STR-56: Proof tests for restore and rollback
Requirements: REQ-17, REQ-16
Visible: no
Product: no
Files: proof/operations/**, proof/results/operations/**, docs/deploy.md, proof/compose.yaml, proof/access/**, and for BUG-374 only web/e2e/lot.spec.ts
## What
- Backup restore: the newest nightly backup, at most 24 hours old, goes into a fresh environment, following `docs/deploy.md` word for word. The app starts and every auction's log verifies: the chains of live, scheduled and cancelled lots, and the results of closed ones (D-19 c).
- Rollback: a deliberately broken release goes out, then is rolled back, with bids arriving throughout.
- Deploy without downtime: a good release replaces the running one while people browse and bid.
- Each publishes its script, timings and results, failures included, in `proof/results/`.
- BUG-284: the launch check pins the healthy answer (status and message) in `proof/access/expected.json` and checks it; checks `/healthz/worker` answers 200 before the healthy rounds; and adds a reconnect, or "restart the API copies", to UNDO, to `on-host`'s header and to the checklist item at `docs/deploy.md:106`; that checklist item also says the check sets the database read-only, ends its open connections and leaves its "Reset …" test accounts.
## Out of scope
Running this on the founder's host. They can repeat it there with the same scripts.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Restore the newest backup into an empty environment | works | The app starts; every closed auction's result passes, and every live, scheduled and cancelled lot's chain passes |
| The newest backup is over 24 hours old | fails properly | The run fails and says the backup is too old |
| Restore with the wrong `SEAL_KEY` | fails properly | The run fails and says which setting is wrong |
| Roll back a broken release | edge | Working again within 10 minutes, with no accepted bid lost |
| Deploy a good release under traffic | works | No failed page or bid, and live pages reconnect |
| The release adds a column, then is rolled back | edge | The older release runs on the newer schema |
| An auction ends during the deploy | edge | Closed once, with one set of emails |
| The launch check with a wrong origin, or with the worker stopped (BUG-284) | fails properly | The run fails and says the answer or the worker was wrong; it never writes "result: pass" |
| A run stopped during the read-only fault, then UNDO (BUG-284) | edge | The printed steps include reconnecting or restarting the API copies, and writes work afterwards |
## Notes
Needs STR-31, STR-52, STR-53 and STR-54.
Closes BUG-284 (medium, test): it gets `Status: fixed` when this story merges. Allan's "yes", 2026-12-27 08:48 EST (relayed by Opus 5.6, msg_ecf0d3821a3b): BUG-284 is fixed here as the only exception to the backlog rule.
Not in scope: BUG-283, BUG-285 and BUG-310 stay on the backlog (Opus 5.6 for the founder, msg_608a1b437a98, under the founder's backlog rule of 2026-12-27).
Order (Opus 5.6 for the founder, msg_2021c0b5462c): BUG-284 is fixed before anyone runs `proof/access/on-host` on a real host. A pass from an earlier version does not count toward closing BUG-76.
- BUG-374 rides in this pull request, as its own `fix BUG-374` run after this story's build, under the founder's "yes" (2026-12-28 about 10:04 EST, relayed by Opus 5.6, msg_c30eb92889ea). Only that bug's commit touches `web/e2e/lot.spec.ts`: it splits the BUG-365 sweep test into one test per window size, keeping every check, under a `Test-change:`. Review rules on it with this story.
- Review (Opus 5.6 for the founder, msg_3aec18108b13): rule on BUG-284's `Test-change: STR-54` and on BUG-374's split of `web/e2e/lot.spec.ts` as two separate rulings. Confirm that every commit on the branch ran with the hooks on: the build report says one scratch commit was made with `--no-verify`, reset at once, made again with hooks on and never pushed.
