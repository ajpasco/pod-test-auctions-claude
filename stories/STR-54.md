# STR-54: Proof tests for payments and privacy
Requirements: REQ-17, REQ-8, REQ-16
Visible: no
Product: no
Files: proof/payments/**, proof/access/**, proof/results/payments/**, proof/results/access/**, docs/deploy.md
## What
- Repeated payment event: the same event sent three times, checked to the cent.
- Cross-account probes: one account tries to read another's drafts, unpublished photos, orders, email and settings, and to change anything of theirs, on every endpoint that takes an ID. Public listings stay readable.
- The resized copies of a draft's photos open by their exact address, as REQ-2 AC4 accepts. The probe checks that no other account is ever given that address (D-19 b).
- The probes are built from `openapi.json`, so a new endpoint cannot be missed.
- Both publish their script and results in `proof/results/`.
## Out of scope
The web security scan (STR-57).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| One payment event sent three times | edge | Recorded once; the fee and seller amount add up to the price |
| Three copies sent at the same moment | edge | Recorded once |
| Every probe as another account, a visitor and a suspended account | fails properly | Each refused, and the data is unchanged |
| Every admin endpoint as an ordinary account | fails properly | Refused |
| Read another account's draft and its unpublished photo uploads | fails properly | Refused |
| Search every answer another account receives for a draft's resized photo address | edge | Never found |
| Read a public listing as another account and as a visitor | works | Readable |
| An endpoint in `openapi.json` with no probe | fails properly | The run fails and names it |
| Run both on a fresh clone | works | One command, with result files |
## Notes
Needs STR-5, STR-36, STR-38, STR-49, STR-50, STR-51 and STR-53.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

Fix BUG-76 (critical): the founder's answer (Opus 5.6, for the founder, msg_0a277499a6d9) gives it to this story with this plan.

1. `docs/deploy.md` says to run the worker on its own computer or its own share of the processor.
2. QA's timing scripts from BUG-72 (copied into this story's worktree at `.pod/screenshots/BUG-72/timing/`) become a probe under `proof/access/`. It compares a known and an unknown email: the answer's time, and the next request's time in the 1 to 6 seconds after. It repeats that with each of the three faults: the database reads but can't write, the queue refuses jobs, and the queue never replies. It runs on `proof/`'s setup, where the worker runs apart from the API.
3. Fix any difference found, or bring it to the founder.
4. Running the probe against the first real host is a launch-check step. BUG-76 stays critical and open until it passes there.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
