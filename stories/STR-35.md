# STR-35: Fingerprints as the founder defined them, and the separate verifier
Requirements: REQ-19, REQ-20, REQ-10, REQ-16
Visible: no
Product: yes
Files: api/app/log/fingerprints.py, api/app/log/entries.py, api/app/log/checks.py, api/app/log/public_log.py, api/app/log/errors.py, api/app/schemas/bid_logs.py, api/tests/log/**, api/openapi.json, web/lib/api/generated/**, web/lib/verify/**, web/components/verify-result/**, web/components/save-log/**, web/tests/fingerprints.test.ts, web/tests/verify.test.ts, tests/vectors/**, bin/tamper, bin/log-inventory, bin/verify-all, bin/live-check, tools/verifier/**, README.md, docs/deploy.md
## What
- Every log entry's fingerprint is SHA-256 of the previous fingerprint (64 lowercase hex, 64 zeros for the first) followed directly by the canonical JSON of `{lot, seq, kind, data}`. One function does it everywhere: the server's writer and checks, the page's checks and failed-check marking, `bin/tamper`, the shared vectors and the separate verifier (REQ-19).
- The founder's sample, copied to `tests/vectors/sample-1268.json`, gives all 19 `hash` and `code` values in pytest and in Node, through a reader that lives only in the tests.
- **Save log** gives `start` and `price` at the top, `lot` on every entry and `code` on every bid; the status word, cents and one list of entries stay (REQ-20).
- Anyone with Node.js runs `node verify.mjs auction-log.json` and sees the same checks as the page, each pass or fail, with the winner and price. It exits 0 when all pass and 1 when any fails, needs no account, network or install, and carries an open-source license and its own short README.
- `bin/log-inventory` prints the log entries, closed auctions and published fingerprints of the database it is pointed at. `bin/verify-all` runs the verifier over every closed auction's saved log and fails if any fails. `bin/live-check` also verifies the newest closed auction.
- `docs/deploy.md` gains the founder's four-item launch checklist: no proof test fails, `bin/verify-all` passes, staging and production are kept apart, the deployment is set up for 99.5% uptime.
## Out of scope
Checking a live auction's result, which does not exist yet. Reading the sample's own file shape in the app's verifier. Reading the file from one snapshot (REQ-20 AC5), which is BUG-184.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| The founder's sample in pytest and in Node | works | 19 of 19 `hash` and `code` values reproduce |
| A new auction's first entry | works | Its previous fingerprint is 64 zeros, and its fingerprint matches the formula in both languages |
| A reason with accented letters, in the vectors | edge | Python and JavaScript give the same fingerprint |
| A saved file whose entry names another lot | fails properly | "Entries unbroken and in order" fails at that entry, on the page and in the verifier |
| A bid's `code` that does not match its number and fingerprint | fails properly | The check fails and names the entry |
| `start` differs from the opened entry's | fails properly | The check fails and names the entry |
| A sold file whose `price` differs from the result | fails properly | The check fails |
| Save a live, a scheduled, an unsold and a cancelled log | edge | `start` in all four; `price` the current price while live, empty for the other three; no maximums or salts while live |
| Saved log of the Technics sale, in the verifier | works | Every check passes, Bidder 4 at $780, exit 0 |
| The shared bad logs, and a log changed with `bin/tamper` | fails properly | The same failed check and entry as the page, exit 1 |
| Saved log of a live auction, in the verifier | edge | It checks the chain, says the maximums are still sealed, and claims no result |
| Missing file, not JSON, or another JSON file | fails properly | One plain sentence and exit 2, with no stack trace |
| Run the verifier with no network | works | The same result |
| `bin/verify-all` with every closed auction good, then one tampered | works | Pass for each; then fail naming that auction, exit 1 |
| `bin/live-check` with a tampered newest auction, and with none closed | edge | It fails; it passes |
| `bin/log-inventory` on development | works | Three counts, and nothing personal |
## Notes
Needs STR-33 and STR-34.
REQ-19 and REQ-20 ship before the separate verifier and the public copy (STR-37). The one-by-one order follows story numbers, so they are built here, with the verifier, rather than in a later story.
Before this ships, `bin/log-inventory` runs on every environment the founder names (REQ-19 AC6). If any but development holds a log entry or a published fingerprint, stop and ask the founder. Development is rebuilt by naming a new `POD_DATABASE` and loading the sample data again. Stored fingerprints are never rewritten (rule 16 of `rules/fastapi.md`): no migration.
The lot check adds to BUG-181's fix; it does not replace it.
Use the MIT license unless the founder names another.
Open bugs this story fixes: BUG-181, BUG-175, BUG-186 and BUG-193. The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.
