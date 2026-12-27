# STR-65: Bid history in the lot
Requirements: REQ-24, REQ-14, REQ-10
Visible: yes
Product: yes
Files: api/app/routers/bid_logs.py, api/app/log/public_log.py, api/app/schemas/bid_logs.py, api/tests/log/test_public_log.py, api/openapi.json, web/lib/api/generated/**, web/lib/api/bid-logs.ts, web/components/lot-dialog/**, web/components/bid-log/**, web/components/bid-panel/**, web/e2e/lot.spec.ts, web/e2e/bid-history.spec.ts
## What
- The [lot](../docs/mockup.html#b-lot)'s right column shows the bid history after the countdown and before the increment and bid form: the four newest bids, each with its number, bidder, "Sealed" or the revealed maximum, receipt code and time.
- **Show earlier bids** loads four more. **View bid log** opens the full log, where **Save log** is.
- A new bid appears at the top within 1 second. At the close, the list shows the revealed maximums.
- The order is the same at every width; on a phone the history sits in the stacked bidding details, before the bid form.
- Every state keeps the history: Scheduled, Live (leading, outbid or not bid), Sold, won and Unsold, and after the user bids. Cancelled lots keep their log instead.
## Out of scope
Opening, extension and close entries in the lot, which stay in the full log.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| A live lot with 6 bids | works | The four newest, newest first, each with number, bidder, "Sealed", code and time |
| **Show earlier bids** | works | The other two follow, and the button goes |
| **View bid log** | works | The full log opens with **Save log** |
| Another bid arrives | works | It shows at the top within 1 second |
| The lot closes | edge | The list shows each revealed maximum |
| A Scheduled or Live lot with no bids | edge | "No bids yet." |
| An Unsold lot | edge | "No bids." |
| A lot with an extension | edge | Only bids are listed |
| The log endpoint with `only=bids` on a live lot | fails properly | No maximum or salt in the answer |
| 390 pixels wide | edge | The history sits before the bid form, as in the page's markup at every width |
| A long history on a short window | edge | The dialog stays within 90% of the height and scrolls inside |
| Bid, then look at the lot as leading, then as outbid | works | The history stays in both |
| A cancelled lot | edge | Its log, as before |
## Notes
Needs STR-16, STR-28, STR-29 and STR-32.
The list loads its first page again when the lot's live bid count or status changes.

Open bugs this story settles (both files: "Goes with STR-65"): BUG-144 (low) and BUG-151 (medium), where Review bid falls below a short phone's screen. REQ-24 AC4 puts the bid history before the bid form on phones, and `docs/prd.md:296-300` accepts Review bid below the first phone screen. QA checks both at the sizes in their files. Each gets `Status: fixed` when this story merges, or a note saying what remains.
It builds after STR-79, which changes `web/components/lot-dialog/**` and `web/components/bid-log/log-entry.tsx` too.

Open bugs this story also settles: BUG-326 (low, a dead `styles.dialog` in `lot-dialog.tsx:36`) and BUG-328 (low, keep "No match" when `LogEntry` is `plain`), both from .pod/reports/STR-79-review-20261227T004117Z.md.
