# STR-56: Proof tests for restore and rollback
Requirements: REQ-17, REQ-16
Visible: no
Product: no
Files: proof/operations/**, proof/results/operations/**, docs/deploy.md, proof/compose.yaml
## What
- Backup restore: the newest nightly backup, at most 24 hours old, goes into a fresh environment, following `docs/deploy.md` word for word. The app starts and every auction's log verifies: the chains of live, scheduled and cancelled lots, and the results of closed ones (D-19 c).
- Rollback: a deliberately broken release goes out, then is rolled back, with bids arriving throughout.
- Deploy without downtime: a good release replaces the running one while people browse and bid.
- Each publishes its script, timings and results, failures included, in `proof/results/`.
- BUG-283: `docs/deploy.md` says the worker needs a separate machine, or CPUs set aside for it (pinning, or limits on every process that add up to no more than the machine has), not just a CPU limit of its own; `proof/compose.yaml` matches, or the report says why it stays (Opus 5.6 for the founder, msg_9e78cba6ce3a).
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
| `docs/deploy.md` and `proof/compose.yaml` on the worker's processor share (BUG-283) | works | A separate machine, or CPUs set aside for the worker; a CPU limit alone is not offered as enough |
## Notes
Needs STR-31, STR-52, STR-53 and STR-54.
Closes BUG-283 (low, prd): it gets `Status: fixed` when this story merges.
