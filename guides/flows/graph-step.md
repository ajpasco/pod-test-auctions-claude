# Graph step

Start for a graph-plan step of two or more stories, once the step before has merged. `story-loop` holds for each story except where this card differs.

1. In the batch worktree, run `./run-role --steps <N>`, N from the `Plan:` line in `.pod/memory/now.md`. If it refuses, or its steps differ from the approved plan, show the change and ask as `mid-batch` does. Create each story's worktree from one batch commit.
2. Start each role from its story worktree with `<batch path>/run-role --detach <role> STR-<n>`, as its own command; it confirms the start only.
3. Each story runs build, review and QA in order, independently. Planning, batch review, batch QA, demos and release stay one at a time.
4. Rotate `./run-role --wait 60` through the worktrees, name the story in each line you relay, and read each report. Keep each story's stage and results in `.pod/memory/now.md`. After a clear, check every worktree first. If a role stopped without a report, pause and tell the founder.
5. Before starting or merging anything, read every worktree's newest report. A `blocked` one freezes the step: a running role may finish; save its result. Ask one question naming the story, with your recommendation. Settle any other question and recheck every story against the answers.
6. Merge one at a time in the step's order, even when a later story finishes first, with the usual checks and unchanged test lock, at the founder's pace.
7. After each merge, let any role in the next story's worktree finish. In the batch worktree, run `git fetch origin` and `git merge --ff-only origin/<batch>`. Merge the batch into that worktree; on a conflict, run `build`. In both, `git merge-base --is-ancestor <that merge commit> HEAD` must succeed. Then run review, QA, the test lock, `--tests` if the full tests run here, and CI on that head, repeating review and QA after any repair.

Next: once all merge, `story-loop` for the next step, or `batch-stop` when the batch is done.
