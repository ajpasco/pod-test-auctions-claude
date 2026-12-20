# STR-28: Public bid log of a live auction
Requirements: REQ-10
Visible: yes
Product: yes
Files: api/app/routers/bid_logs.py, api/app/log/public_log.py, api/tests/log/test_public_log.py, web/app/(public)/lots/**, web/app/(public)/@dialog/**, web/components/bid-log/**, web/components/lot-dialog/**, web/components/save-log/**, web/lib/api/bid-logs.ts, api/app/log/errors.py, web/e2e/bid-log.spec.ts
## What
- Anyone selects the bid count on a lot and reads its [bid log](../docs/mockup.html#v-log-live), newest first: bid number, bidder number, "Sealed", receipt code and time. **Show earlier bids** loads more.
- Opened, extended and cancelled entries appear in their place.
- **Save log** downloads the whole log as a JSON file. While the auction is live it leaves out maximums and salts.
- A [cancelled lot](../docs/mockup.html#b-cancelled) shows the end of its log, with the maximums still sealed.
## Out of scope
Revealed maximums (STR-33) and checking a receipt (STR-36).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Visitor opens the log of lot 1308 | works | Bid 47 first, every maximum "Sealed" |
| **Show earlier bids** to the end | works | Every bid once, then the opened entry |
| **Save log** on a live lot | works | Valid JSON with the pinned field names, each fingerprint recomputes, and no maximum or salt |
| Read the API's answer and the file | edge | No display name, email or account ID |
| Lot with no bids | edge | Only the opened entry |
| Cancelled lot with bids | edge | It ends with the cancelled entry, and every maximum stays sealed |
| Log of an unknown lot or a draft | fails properly | Not found |
| The log fails to load | fails properly | The shared message with a way to try again |
## Notes
Needs STR-16 and STR-24.
A test pins the JSON shape, because the verifier depends on it.
The code and time keep their sides in every entry (BUG-4).
