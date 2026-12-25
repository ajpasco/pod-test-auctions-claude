# STR-72: Verify a bid lists closed auctions
Requirements: REQ-25, REQ-10, REQ-6
Visible: yes
Product: yes
Files: api/app/routers/lots.py, api/app/listings/browse.py, api/app/schemas/lots.py, api/tests/listings/test_browse.py, api/tests/listings/test_recently_closed.py, api/openapi.json, web/lib/api/generated/**, web/lib/api/lots.ts, web/app/(public)/verify/**, web/components/closed-auctions/**, web/components/verify-result/**, web/e2e/verify-list.spec.ts
## What
- Below the receipt code field and the saved receipts, [Verify a bid](../docs/mockup.html#v-verify) lists closed auctions, most recently closed first, 24 a page. Each shows the photo, title, lot number, final price or "Unsold", and when it closed.
- Selecting one opens that auction's Verify result on this page, which runs the checks.
- Cancelled auctions are left out, because they have no result to verify.
## Out of scope
Searching this list. A new web address for it.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Open Verify a bid as a visitor and signed in | works | The list below the code field (and the saved receipts), newest closed first |
| Select the Technics SL-1200 MK2 | works | Nine matching bids, a $790 winning maximum, a $770 runner-up and a $780 price |
| Select an Unsold auction | works | "No bids, so there is no winner or price." and its two checks |
| A cancelled auction | edge | Not listed |
| 30 closed auctions | works | 24, then 6 on the next page |
| Two auctions closed at the same moment | edge | Ordered by auction, the same on every load |
| `GET /api/lots` with `sort=recently_closed` or `status` but not `show=closed` | fails properly | Refused |
| `status=sold&status=unsold` | works | One list of both, newest closed first, each with `closed_at` |
## Notes
Needs STR-33 and STR-36.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Open bugs to fix in this story (the founder's batch 13 answer, Opus 5.6, for the founder, msg_50034da6a6de: "BUG-249 and BUG-250 wait for STR-72."):
- BUG-249: Check receipt from the catalog's lot dialog leaves the dialog open over Verify a bid.
- BUG-250: Receipt found on a tampered log shows no "Check failed", and its won/lost sentence can contradict the failed check.
