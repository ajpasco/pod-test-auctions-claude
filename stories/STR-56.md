# STR-56: Proof tests for restore and rollback
Requirements: REQ-17, REQ-16
Visible: no
Product: no
Files: proof/operations/**, proof/results/operations/**, docs/deploy.md
## What
- Backup restore: the newest nightly backup, at most 24 hours old, goes into a fresh environment, following `docs/deploy.md` word for word. The app starts and every auction's log verifies: the chains of live, scheduled and cancelled lots, and the results of closed ones (D-19 c).
- Rollback: a deliberately broken release goes out, then is rolled back, with bids arriving throughout.
- Deploy without downtime: a good release replaces the running one while people browse and bid.
- Each publishes its script, timings and results, failures included, in `proof/results/`.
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
## Notes
Needs STR-31, STR-52 and STR-53.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.
