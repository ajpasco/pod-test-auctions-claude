role: batch-review
story: proofs
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-28T21:27:31Z
finished: 2026-12-28T21:34:00Z
exit: 0
tokens: input=24 cached=1591339 cache_write=238427 output=37562
turns: 53
cost_usd: 5.64
verdict: pass
commits:
tests:
screenshots:
---
I read the whole batch diff, STR-55, STR-56, BUG-284, BUG-374, the PRD (REQ-16, REQ-17), docs/spec.md, both rules files, and the build, review, QA and fix reports. I ran nothing: this role is read-only, and git objects were not readable, so commit order comes from the diff's commit list.

Verdict: pass. There is no critical or high `fix` finding, and both locked-test changes are valid. The batch changes no app code under api/app or web/, so no account can reach another's data through it.

Nothing was fixed; this role does not edit.

- `fix` (medium, backlog): 1, both stories' bid proofs pass when valid bids are refused with a 4xx.
- `founder`: 2, BUG-382 is worse than its file says; 5, `.gitleaksignore`; 6, approvals recorded through a relay, including a deleted story.
- Set aside: 3, BUG-136's category; 4, copied files that already differ; 7, two fixed bugs without `Status: fixed`.

Carried forward: the STR-56 review's `founder` finding 3 (one `--no-verify` scratch commit). I could not confirm it either.

Test-change rulings

test-change: d52f19e valid (STR-54, for BUG-284). I agree with the story review.
- The `Why:` matches the diff in proof/access/reset_timing.py and expected.json: UNDO moves below RECONNECT and gains it, `UNDO[2:]` becomes `UNDO[2:4]` (the same two statements), and two checks are added.
- Each early return (reset_timing.py:380-384, 412-421) follows a failed check, so a stopped run still fails. Nothing is removed or loosened.
- `To pass as written:` holds. The old probe passes with a refused origin, a stopped worker or read-only API copies, so no app code is at fault and there is none to write.

test-change: 43883c7 valid (BUG-365, for BUG-374). I agree with the story review.
- Each of the six tests runs the same sign-in, viewport, open, row wait, sweep and both expectations (web/e2e/lot.spec.ts:466-488).
- `open` loads the page fresh (lot.spec.ts:44-48), as it did inside the old loop, so no state carried between sizes is lost.
- No timeout is set, and nothing is skipped or retried. The only thing that grows is Playwright's 30 s limit, now one per size, which is not a BUG-365 check.
- `To pass as written:` holds: the old test failed only on time, which app code does not control.

Findings

1. Stories: STR-55, STR-56. Files: proof/load/close.py:110-119; proof/operations/_ops.py:227-231; proof/operations/deploy.py:92; proof/operations/rollback.py:126-130
Problem: The rule for a bid that did not go through is written twice, and neither version fails on a 4xx.
- The close proof reports refusals only. Its one refusal check counts `too_fast`, a code the API never sends; the real one is `too_many_bids` (api/app/auctions/errors.py:60). That is BUG-375.
- The deploy and rollback proofs count a bid as failed only with no answer or a 5xx. That is BUG-380.
- So across the batch's evidence for REQ-16 AC5, REQ-16 AC8, REQ-17 AC7 and AC10, no check fails if the app turns away valid bids with 401, 403, 409 or 429 under load, during a deploy or after a rollback.
- The page checks are soft in the same way: the operations balancer retries 502 and 503 (BUG-385), and the published rollback run has one failed page with no time or status (BUG-381).
Label: fix
Reason: Every run has this gap; each half was confirmed by its story review. The published and QA runs show nothing hidden (2,998 of 3,000, 250 of 250, 49 of 65 with 16 listed 500s), so the passes look true, but they were not checked. This is medium, so it goes to the backlog and does not block.
Suggested fix: Fix BUG-375 and BUG-380 together with one rule: any answer but 201 fails, except a `maximum_out_of_range` refusal of a bid overtaken in flight. Do BUG-381 and BUG-385 in the same pass, then publish new load and operations runs. close.py is locked, so its part needs a `Test-change: STR-55`.
Likely: 85%
Severity: medium
Category: test

2. Stories: STR-56 (BUG-382). Files: stories/BUG-382.md:3-10; api/app/auctions/bidding.py:145; api/app/log/reveals.py:23-27; api/app/settings.py:89; docs/deploy.md:220-221
Problem: BUG-382 says that after a restore with the wrong `SEAL_KEY`, live auctions "stay stuck until someone notices". The code shows more harm than that.
- The app starts with any valid key (settings.py:89) and keeps accepting bids, sealing each new one with the wrong key (bidding.py:145).
- The close opens every seal of an auction with the one current key (reveals.py:23-27).
- So an auction that takes a bid before anyone notices holds seals under two keys and cannot close under either. Putting the right key back does not fix it; someone must re-seal those bids by hand with both keys.
- The bug file gives no workaround.
Label: founder
Reason: It needs a real restore with a changed key, which the runbook now warns against, so the chance is unchanged at about 25%. It concerns a secret setting, so below 30% it is `founder`, never set aside. I am about 50% sure high is the right rating rather than medium; the founder should decide with the corrected description. A start-up check that refuses a key which cannot open the unrevealed seals would close it.
Right lines for stories/BUG-382.md:
Severity: high
Category: core-flow
Likely: 25%

3. Stories: STR-55 (the note added to BUG-136). File: stories/BUG-136.md:3-4, 12
Problem: This batch records that BUG-136 failed the GitHub test job by chance on pull request #177, and CI was rerun. guides/defects.md says a test-only defect that breaks CI is `deploy`. The file still says `test`.
Label: set aside
Reason: BUG-136 was not filed in this batch and the diff does not add "Re-rate every open bug.", so it is outside check 11. `severity.deploy=low-critical` in pod.config lets it stay medium, so nothing blocks. The orchestrator can correct the Category line.
Right lines for stories/BUG-136.md:
Severity: medium
Category: deploy
Likely: 80%

4. Stories: STR-55, STR-56. Files: proof/operations/nginx.conf:1-6 against proof/support/nginx.conf:3-7; proof/operations/run against proof/run; proof/operations/worker.Dockerfile:4, 16-22 against proof/support/api.Dockerfile; proof/load/test_run.py and proof/operations/test_run.py
Problem: STR-56 copied files that STR-55 changed or that already existed, and one copy already differs.
- operations/nginx.conf says it is support/nginx.conf with its copies moved out, but lacks the `worker_connections 8192` STR-55 added.
- proof/operations/run repeats about 80 lines of proof/run, including the result file format both `test_run.py` files parse.
- worker.Dockerfile repeats api.Dockerfile's lines and pins.
- There are now five `test_run.py` files with the same `clone`, `commit` and `run`. pytest's default import mode cannot collect two of them in one session, and proof/access/test_launch_check.py:30 imports `test_run` by bare name.
Label: set aside
Reason: Nothing fails today: the operations traffic needs few connections, and each README runs one test file at a time. The harm is a later change made to one copy and not the other.
Likely: 20%
Severity: low
Category: test

5. Stories: STR-56 (commit 2359e27). File: .gitleaksignore:2-3
Problem: Two lines tell the secret scan to skip two matches. No story's `Files:` names this file.
Label: founder
Reason: It changes what the secret scan reports, so it is `founder`, never set aside. I checked both: each is the image tag `lotline-proof-api:d52f19e38292-broken`, where the hash is commit d52f19e's own. One is at proof/results/operations/20261228T150557Z-d52f19e.md:95 and the other at .pod/reports/STR-56-review-20261228T174434Z.diff:3553. Each line names one commit, file and line, so nothing else is skipped. The commit cites the founder's "yes", relayed.
Likely: 2%
Severity: low
Category: prd

6. Stories: STR-55, STR-56. Files: stories/STR-80.md (deleted); stories/STR-56.md:28-32; stories/BUG-374.md:15; stories/BUG-382.md:16
Problem: The batch rests on decisions recorded as the founder's through a relay ("relayed by Opus 5.6" or "Opus 5.6 for the founder"). I cannot confirm any of them from the diff.
- BUG-284 and BUG-374 were fixed as backlog exceptions.
- The two `.gitleaksignore` lines were added.
- STR-80 was removed from the plan and its story file deleted, while .pod/reports/STR-80-ci-20261228T144907Z.md stays and BUG-374 points to it.
- BUG-382 was kept on the backlog at the review's rating.
Label: founder
Reason: AGENTS.md says no agent approves on its own, and story order is the founder's. Each change is small and matches its note, and none of STR-80's code reached the batch (no change to checks/ or web/playwright.config.ts). The founder can confirm these when merging.
Likely: 5%
Severity: low
Category: prd

7. Stories: STR-56. Files: stories/BUG-284.md; stories/BUG-374.md
Problem: Both bugs are fixed in this batch, and neither file has a `Status: fixed` line. STR-56's note says BUG-284 gets it when the story merges; both files say only "Fixed in STR-56".
Label: set aside
Reason: This is housekeeping, and "merges" may mean the batch pull request. The orchestrator should add both lines by then, so the BUG-76 launch check is not held back by a bug that looks open.
Likely: 60%
Severity: low
Category: prd

Checks
1. Conflicts: none that breaks a run. `${PROOF_DATABASE:-lotline_proof}` in proof/compose.yaml leaves the other suites' database as it was. The merged README.md and proof/README.md read true.
2. Same logic twice: findings 1 and 4.
3. Rules bent: both stories changed files outside `Files:` (README.md, proof/README.md, proof/run, proof/support/nginx.conf), each with a reason in its build report. Together they are still only documentation and the runner.
4. Data: the only migration is the broken release's, built into its own image with a working downgrade. The proofs' `ops_runs` updates touch only the proof database.
5. Coverage: every matrix row of both stories has a check, apart from finding 1. The load tier trigger (docs/spec.md:74) and the 1 CPU, 2 GB estimate are not settled by this run; that is BUG-379.
6. Cross-account: no app change.
7. Leftovers:
   - No debug code and no secrets; proof/support/env.sh's values are made up.
   - `PROOF_RESTORE_FAULT` is a documented test switch, and the result file names it when set.
   - Files no story names: findings 5 and 6.
8. Earlier set-asides: BUG-376 to BUG-379, BUG-383 to BUG-385 and BUG-107 add up to no more than finding 1.
9. Order: 54a60a6 (`Tests: STR-55`) comes before 25e5847, and 93f5d09 (`Tests: STR-56`) before d52f19e. BUG-374's only commit is its test change.
10. Test changes: both valid, above.
11. Ratings of bugs filed in this batch: BUG-374 to BUG-381 and BUG-383 to BUG-385 fit the guide and pod.config. BUG-382 is finding 2.
12. No change to kit files, rules, agent configuration, .github/, release.config, checks/ or the `Full tests on:` line.

Notes, not findings
- The published results are from 25e5847 and d52f19e, not the batch head. QA's later runs passed but were not committed. Launch needs runs at the launch commit, after finding 1.
- checks/ runs none of the proof tests, and checks/lint and checks/types do not cover proof/ or load/. The spec has them run before launch, so this is as designed and older than this batch.
