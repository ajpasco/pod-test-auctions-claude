# STR-55: Proof tests for speed and load
Requirements: REQ-17, REQ-16, REQ-5
Visible: no
Product: no
Files: load/**, proof/load/**, proof/results/load/**
## What
- Load at the close: k6 holds 1,000 watchers on one auction and sends 50 bids a second for the 60 seconds before its end time as it stands when the load starts, about 3,000 bids. Each accepted bid extends the end as REQ-4 says. After the 60 seconds no more bids are sent, and the auction closes 2 minutes after the last accepted one (D-19 a).
- Accepted bids and refusals are counted apart, and both answer times are reported.
- Search at scale: searches across 100,000 seeded listings.
- Page speed: the browse page, a lot and the other main pages.
- Each publishes its script, the machine it ran on and its results, failures included, in `proof/results/`.
## Out of scope
Tuning the app. A missed target becomes a bug story.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| 1,000 watchers and 50 bids a second for 60 seconds | edge | No accepted bid lost, updates within 1 second, 95% of accepted bids answered within 500 ms |
| Count the answers | edge | Accepted and refused counted apart, with each one's times in the result file |
| The end time as bids extend it | edge | The end moves with each accepted late bid, and the auction closes 2 minutes after the last accepted one |
| Compare answers with the log afterwards | edge | Every accepted bid is in the log once, and it verifies |
| 100,000 listings | edge | 95% of searches within 1 second |
| Main pages | works | 95% load within 2 seconds |
| A watcher that drops in the rush | edge | It reconnects and ends with the final price |
| A run that misses a target | fails properly | Exit 1, with the miss in the result file |
## Notes
Needs STR-19, STR-31 and STR-53.
The bids come from enough accounts to stay under 20 a minute each: at least 150.
Refusal times are reported but are not held to the 500 ms target (REQ-17 AC7).

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
