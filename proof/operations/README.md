# Operations proof tests

The published proofs of REQ-17 AC9 (backup restore) and AC10 (rollback), and of REQ-16 AC8's deploys without downtime. Each one runs the written steps of [docs/deploy.md](../../docs/deploy.md) in the production-like setup of [proof/compose.yaml](../compose.yaml), and its script, timings and results, failures included, go to [proof/results/operations/](../results/operations/). They run before launch, not on every pull request.

```
proof/operations/run                 # restore, rollback and deploy
proof/operations/run restore         # only those named
```

It needs what `proof/run` needs (Docker with Compose, and Playwright's Chromium from `bin/setup`). It builds this commit's images, the next release's front end with a commit of its own (`<commit>-next`) and the broken release of [releases/](releases/). Each test then gets a fresh setup, which it may stop, replace or lose, and which is removed after it. It exits 0 when every test passes and 1 when any fails; the result file's path prints last. A run takes about 30 minutes, the first build longer.

[compose.yaml](compose.yaml) adds to the proof setup: a worker with `pg_dump` and `pg_restore` 19, as the runbook asks of the worker's computer; a load balancer whose copies the proofs rewrite and reload ([nginx.conf](nginx.conf)), as a host sends traffic to new copies; and the next release's copies, `api3`, `api4`, `web3`, `web4` and `worker2`, beside the running ones.

| Test | What it does | Expected |
| --- | --- | --- |
| [restore](restore.py) | Makes a sold, an unsold, two live, a scheduled and a cancelled auction, lets a day pass so the worker takes the nightly backup, then loses the whole environment, database and bucket. A fresh one is made from the backup alone by the runbook's "Restore", whose commands are read from `docs/deploy.md` and run as written, with only the placeholders filled in | The newest backup is at most 24 hours old; both migration branches show a revision; the restored `SEAL_KEY` opens every sealed maximum; `bin/live-check` passes; every auction is there with its status and entries, and its saved log passes the separate verifier: the chains of live, scheduled and cancelled lots and the results of closed ones (D-19 c); a live lot closes afterwards, and its result verifies |
| [rollback](rollback.py) | Six bidders raise their maximums every few seconds and visitors load pages throughout. The broken release, whose migration adds a column and whose every bid fails while its health checks pass, goes out by "Later deploys"; once a bid fails on it, "Roll back" puts the release before back, leaving the database as it is | Working again within 10 minutes of the broken release taking traffic; every accepted bid in the saved log and the database, which verifies; the release before runs on the newer schema, with no failed bid or page after the rollback |
| [deploy](deploy.py) | The same traffic, and a lot page held open in Chromium, while the next release replaces the running one by "Later deploys". Another auction ends during the deploy, as the old copies stop and the worker restarts | No failed page or bid; the open page shows a bid made after the deploy with no reload; `bin/deployed-commit` gives the next release; the ended auction closes once, with one email each to the winner, the seller and the other bidder, and verifies |

A failed bid or page is one with no answer, or a 5xx; a page must answer 200. The expected values are in [expected.json](expected.json). `./release merge`'s backup before a release is the kit's own and is not run here.

[test_run.py](test_run.py) runs all three on a fresh clone, and breaks the restore on purpose with `PROOF_RESTORE_FAULT`: `old-backup` makes every backup's record 25 hours older, and the run fails saying the backup is too old; `wrong-seal-key` starts the restored environment with another `SEAL_KEY`, and the run fails naming it.

```
uv run --directory api pytest ../proof/operations/test_run.py
```

The founder can repeat these on a host with the same steps; running them there is not part of this suite.
