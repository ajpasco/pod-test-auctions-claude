# STR-65: Bid history in the lot
Requirements: REQ-24, REQ-14, REQ-10
Visible: yes
Product: yes
Files: api/app/routers/bid_logs.py, api/app/log/public_log.py, api/app/schemas/bid_logs.py, api/tests/log/test_public_log.py, api/openapi.json, web/lib/api/generated/**, web/lib/api/bid-logs.ts, web/components/lot-dialog/**, web/components/bid-log/**, web/components/bid-panel/**, web/e2e/lot.spec.ts, web/e2e/bid-history.spec.ts, web/e2e/bid.spec.ts, web/e2e/verify-bid.spec.ts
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

It builds after STR-79, which changes `web/components/lot-dialog/**` and `web/components/bid-log/log-entry.tsx` too.

Not in scope: BUG-144, BUG-151, BUG-326 and BUG-328 stay on the backlog (Opus 5.6 for the founder, msg_608a1b437a98, under the founder's backlog rule of 2026-12-27). Build only what the requirements ask. If the new layout fixes BUG-144 or BUG-151 anyway, QA says so and the bug gets `Status: fixed`.

Four older locked checks contradict REQ-24 AC1, AC2 and AC4, so they change and the order stays (Opus 5.6 for the founder, msg_826a1683750c, under the founder's delegation of 2026-12-24, after build round 1 was blocked). Only these four change:
- `web/e2e/bid.spec.ts:361` and `:383`, and `web/e2e/lot.spec.ts:315`: only "in view before any scrolling" goes. In its place, at 390 by 700, the history comes before the form, and Review bid, Sign in or Send again can be reached by scrolling inside the dialog and is then fully in view. Everything else in those tests stays: both lots, both standings, the order of photo, bidding and description, and the close button's place.
- `web/e2e/verify-bid.spec.ts:305`: look for "Show earlier bids" inside the Bid log dialog. Nothing else changes.
- One `Test-change:` commit per file, each with a `Why:` that quotes REQ-24 AC1, AC2 or AC4 and the mockup, and a `To pass as written:`. The review rules on each.
- QA adds phone pictures of the lot at 390 by 700: at the top, and scrolled to the button.
