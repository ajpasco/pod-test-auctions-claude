# STR-35: Separate verifier
Requirements: REQ-10, REQ-16
Visible: no
Product: yes
Files: tools/verifier/**, bin/live-check, api/tests/log/test_live_check.py, README.md, docs/deploy.md
## What
- Anyone with Node.js runs `node verify.mjs auction-log.json` on a saved log and sees the same checks as the page, each pass or fail, with the winner and price.
- It exits 0 when all pass and 1 when any fails.
- It runs the same files as the page, needs no account, network or install, and carries an open-source license and its own short README.
- `bin/live-check` now also verifies the newest closed auction.
## Out of scope
Checking a live auction's result, which does not exist yet.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Saved log of the Technics sale | works | Five passes, Bidder 4 at $780, exit 0 |
| The shared bad logs | fails properly | The same failed check and entry as the page, exit 1 |
| Saved log of a live auction | edge | It checks the chain, says the maximums are still sealed, and claims no result |
| Missing file, not JSON, or another JSON file | fails properly | One plain sentence and exit 2, with no stack trace |
| Run with no network | works | The same result |
| `bin/live-check` with a tampered newest auction, and with none closed | edge | It fails; it passes |
## Notes
Needs STR-33.
Use the MIT license unless the founder names another.
