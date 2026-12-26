# STR-56: Proof tests for restore and rollback
Requirements: REQ-17, REQ-16
Visible: no
Product: no
Files: proof/operations/**, proof/results/operations/**, docs/deploy.md, proof/compose.yaml, proof/access/**
## What
- Backup restore: the newest nightly backup, at most 24 hours old, goes into a fresh environment, following `docs/deploy.md` word for word. The app starts and every auction's log verifies: the chains of live, scheduled and cancelled lots, and the results of closed ones (D-19 c).
- Rollback: a deliberately broken release goes out, then is rolled back, with bids arriving throughout.
- Deploy without downtime: a good release replaces the running one while people browse and bid.
- Each publishes its script, timings and results, failures included, in `proof/results/`.
- BUG-283: `docs/deploy.md` says the worker needs a separate machine, or CPUs set aside for it (pinning, or limits on every process that add up to no more than the machine has), not just a CPU limit of its own; `proof/compose.yaml` matches, or the report says why it stays (Opus 5.6 for the founder, msg_9e78cba6ce3a).
- BUG-284: the launch check pins the healthy answer (status and message) in `proof/access/expected.json` and checks it; checks `/healthz/worker` answers 200 before the healthy rounds; and adds a reconnect, or "restart the API copies", to UNDO, to `on-host`'s header and to the checklist item at `docs/deploy.md:106`; that checklist item also says the check sets the database read-only, ends its open connections and leaves its "Reset …" test accounts.
- BUG-310: `docs/deploy.md` gains one paragraph on the saved Stripe account: only the founder decides to change it, and how the change is made once they have. It offers no way to move payments to another account without that decision.
- BUG-285: `proof/access/on-host:5` and `docs/deploy.md:106` both say: "It needs DATABASE_URL, the most sensitive of the app's secrets, and no others. Let only that computer reach the database, and remove that access and the copied URL afterward."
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
| The launch check with a wrong origin, or with the worker stopped (BUG-284) | fails properly | The run fails and says the answer or the worker was wrong; it never writes "result: pass" |
| A run stopped during the read-only fault, then UNDO (BUG-284) | edge | The printed steps include reconnecting or restarting the API copies, and writes work afterwards |
| on-host and deploy.md on what the check needs (BUG-285) | works | Both name DATABASE_URL as the most sensitive secret and say to limit and then remove the access |
| deploy.md on the saved Stripe account (BUG-310) | works | Only the founder decides to change it; no other way to move payments to another account is offered |
## Notes
Needs STR-31, STR-52, STR-53 and STR-54.
Closes BUG-283 (low, prd), BUG-284 (medium, test), BUG-285 (low, prd) and BUG-310 (medium, prd): each gets `Status: fixed` when this story merges.
Order (Opus 5.6 for the founder, msg_2021c0b5462c): BUG-284 is fixed before anyone runs `proof/access/on-host` on a real host. A pass from an earlier version does not count toward closing BUG-76.
