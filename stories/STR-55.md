# STR-55: Proof tests for speed and load
Requirements: REQ-17, REQ-16, REQ-5
Visible: no
Product: no
Files: load/**, proof/load/**, proof/results/load/**
## What
- Load at the close: k6 holds 1,000 watchers on one auction and sends 50 bids a second in its last minute.
- Search at scale: searches across 100,000 seeded listings.
- Page speed: the browse page, a lot and the other main pages.
- Each publishes its script, the machine it ran on and its results in `proof/results/`.
## Out of scope
Tuning the app. A missed target becomes a bug story.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| 1,000 watchers and 50 bids a second | edge | 95% of bids answered within 500 ms, and updates within 1 second |
| Compare answers with the log afterwards | edge | Every accepted bid is in the log once, and it verifies |
| 100,000 listings | edge | 95% of searches within 1 second |
| Main pages | works | 95% load within 2 seconds |
| A watcher that drops in the rush | edge | It reconnects and ends with the final price |
| A run that misses a target | fails properly | Exit 1, with the miss in the result file |
## Notes
Needs STR-19, STR-31 and STR-53.
The bids come from enough accounts to stay under 20 a minute each: at least 150.
