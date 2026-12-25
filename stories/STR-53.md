# STR-53: Proof tests for auctions
Requirements: REQ-17, REQ-4, REQ-16
Visible: no
Product: no
Files: proof/README.md, proof/compose.yaml, proof/run, proof/support/**, proof/auctions/**, proof/results/auctions/**, bin/verify-all, api/tests/log/test_log_scripts.py
## What
- `proof/` holds a production-like setup in Docker Compose (two API copies, two front ends, a worker, PostgreSQL and the stand-ins) and one command to run each published proof test.
- Last-second rush: 200 bids from 50 accounts in an auction's final second.
- Restart at the close: the app is stopped at an end time, then started.
- Seller bids on their own item, straight to the server.
- Tampered log: one bid changed directly in the database.
- Each run writes its date, commit and full result, failures included, to `proof/results/`.
## Out of scope
Deploy settings: this setup is for tests only. New app behaviour: a failure becomes a bug story.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Last-second rush | edge | One winner with the highest valid maximum, correct extensions, nothing accepted after the final end |
| Restart at the close | edge | One close, with one email each to the winner and the seller |
| Seller bids on their own item | fails properly | Refused, with nothing added to the log |
| Tampered log | fails properly | The page's checks and the separate verifier both fail at that entry |
| Run every auction proof on a fresh clone | works | One command, a result file and exit 0 |
| Break an expected result on purpose | fails properly | The run exits 1 and the result file says which test failed |
## Notes
Needs STR-34, STR-35 and STR-42.
These run before launch, not on every pull request.

Fix BUG-241 (`bin/verify-all` must compare each lot's listed number and status with its file's) before anyone signs the launch check with it. The founder's answer (Opus 5.6, for the founder, msg_5f5a9512dae0) gives it to this story; `bin/verify-all` and its test are added to its Files.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
