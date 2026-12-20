# STR-37: Publish final fingerprints outside the app
Requirements: REQ-10
Visible: yes
Product: yes
Files: api/app/log/publishing.py, api/app/log/due.py, api/app/log/public_log.py, api/local/github.py, api/tests/log/test_publishing.py, web/components/verify-result/**, api/app/log/errors.py, web/e2e/published-copy.spec.ts
## What
- After each auction closes, the worker commits its final fingerprint and full log to the public GitHub repository, one commit for each auction.
- [Result verified](../docs/mockup.html#v-result) then links to that copy with **Compare with the public copy**. Until it is there, it says "Not published yet."
- An existing file is never overwritten.
## Out of scope
Cancelled auctions, which have no result to publish.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| An auction closes | works | One commit with its log and final fingerprint, and the page links to it |
| Run the task twice, or after a crash following the commit | edge | One commit, and the record is saved |
| GitHub is down, then back | fails properly | "Not published yet.", then the sweep publishes it |
| A file with other content already exists | fails properly | It is left alone, and one alert is raised |
| Unsold auction | edge | Published too |
| Read the file | edge | It matches **Save log**, with no name, email or account ID |
| GitHub refuses the token | fails properly | One alert, with no token in the log or event |
## Notes
Needs STR-33.
