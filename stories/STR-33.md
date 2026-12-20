# STR-33: Verify a result
Requirements: REQ-4, REQ-10
Visible: yes
Product: yes
Files: web/lib/verify/**, web/tests/verify.test.ts, tests/vectors/auctions/**, api/app/log/public_log.py, api/app/log/checks.py, api/tests/log/test_checks.py, web/app/(public)/lots/**, web/app/(public)/@dialog/**, web/components/verify-result/**, web/components/closed-result/**, web/components/bid-log/**, web/lib/api/bid-logs.ts, web/e2e/verify-result.spec.ts
## What
- Anyone selects **Verify result** on a closed lot. The [checks run in their browser](../docs/mockup.html#v-checking).
- [Result verified](../docs/mockup.html#v-result) shows the winner, final price, winning and runner-up maximums, the increment and the final fingerprint, and a pass for each check: entries unbroken and in order, maximums match their seals, the rules give the same winner and price, no bids after the end, and no bids from the seller.
- The [closed bid log](../docs/mockup.html#v-log) shows each revealed maximum and whether it matches its seal. **Save log** now includes maximums and salts.
- For a lot with no bids, the checks run and it says "No bids, so there is no winner."
- A Python copy of the checks gives the same answers, for the restore test and `bin/live-check`.
## Out of scope
The failed state's screens (STR-34), the separate verifier (STR-35) and the public copy (STR-37). Until STR-37, the final fingerprint says "Not published yet."
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Verify the Technics sale | works | Five passes; Bidder 4, $780, $790, $770, $10 |
| Watch the network during the checks | edge | The log is fetched once, and no server says pass or fail |
| Lot with no bids | edge | The checks pass, with "No bids, so there is no winner." |
| One bidder only | edge | The starting price, and no runner-up row |
| Auction with extensions, ties and a leader's raise | edge | Every check passes |
| Each shared bad log: changed, missing, swapped or late entry, wrong salt, wrong price, seller's bid | fails properly | The right check fails, in Python and JavaScript |
| **Save log** on a closed lot | works | Maximums and salts are in the file |
| Cancelled or live lot | fails properly | No **Verify result**, and maximums stay sealed |
## Notes
Needs STR-32.
This builds what BUG-2 asks for.
