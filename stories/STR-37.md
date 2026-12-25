# STR-37: Publish final fingerprints outside the app
Requirements: REQ-10
Visible: yes
Product: yes
Files: api/app/log/publishing.py, api/app/log/due.py, api/app/log/public_log.py, api/app/auctions/closing.py, api/local/github.py, api/tests/log/test_publishing.py, api/tests/auctions/test_closing.py, web/components/verify-result/**, api/app/log/errors.py, web/e2e/published-copy.spec.ts
## What
- As soon as an auction's close is recorded, the worker defers the task that commits its final fingerprint and full log to the public GitHub repository, one commit for each auction. The sweep remains the backstop.
- [Result verified](../docs/mockup.html#v-result) shows the final fingerprint beside **Compare with the public copy**, and says the copy's fingerprint must be the same: if they differ, the log was changed after it was published. Until the copy is there, it says "Not published yet."
- An existing file is never overwritten.
## Out of scope
Cancelled auctions, which have no result to publish.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| An auction closes | works | One commit with its log and final fingerprint, and the page links to it |
| The close's transaction commits | works | The publishing task is queued at once, without waiting for the sweep |
| The close rolls back | edge | No task is queued |
| Run the task twice, or after a crash following the commit | edge | One commit, and the record is saved |
| GitHub is down, then back | fails properly | "Not published yet.", then the sweep publishes it |
| A file with other content already exists | fails properly | It is left alone, and one alert is raised |
| Unsold auction | edge | Published too |
| Read the file | edge | It matches **Save log**, with `start`, `price` and each bid's `code`, and no name, email or account ID |
| The result page once published | works | The final fingerprint beside **Compare with the public copy**, and the sentence that the two must match |
| GitHub refuses the token | fails properly | One alert, with no token in the log or event |
## Notes
Needs STR-35.
REQ-19's fingerprints ship before any fingerprint is published, because a published one can never be recomputed (REQ-19 AC5). STR-35 brings them.
Queuing at the close and the fingerprint beside the link are correction C-2 of the phase 2 PRD (REQ-10 AC7, D-23).

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
