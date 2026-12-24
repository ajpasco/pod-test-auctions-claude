# STR-62: Report a refused bid
Requirements: REQ-18, REQ-12
Visible: yes
Product: yes
Files: api/app/main.py, api/app/refusals.py, api/app/routers/bids.py, api/app/schemas/errors.py, api/app/schemas/bids.py, api/tests/auctions/test_report_refusal.py, api/openapi.json, web/lib/api/generated/**, web/lib/api/bids.ts, web/components/report-refusal/**, web/components/bid-refused/**, web/components/bid-review/**, web/components/bid-form/**, web/e2e/report-refusal.spec.ts
## What
- Every screen that shows the server refusing a sent bid, such as [Bid not accepted](../docs/mockup.html#b-ended), [price moved](../docs/mockup.html#b-moved) and [too many bids](../docs/mockup.html#b-fast), shows the support address as text and a **Report a problem** link.
- The link opens the bidder's email app with the subject "Refused bid on lot {lot number}" and a body giving the lot number and title, the time the refusal was shown and the message shown. It never holds the maximum.
- The address comes from the `SUPPORT_EMAIL` setting, in the bid endpoint's refusals only.
- "That didn't go through. Try again." and the panels shown instead of the bid form offer no report.
## Out of scope
A form inside the app for reports. A bid sent after the session ended, which goes to sign-in.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Each refusal of REQ-18 AC1: ended, cancelled, not open yet, own listing, too fast, price moved, the $1,000,000 limit or a maximum already at it, unconfirmed email, suspended account | works | The address as text and **Report a problem** |
| Open the link for lot 1308 | works | Subject "Refused bid on lot 1308"; body with lot number, title, time and message, and no maximum |
| A title with "&", accents and a line break | edge | The subject and body arrive whole, percent-encoded with `%0D%0A` line breaks |
| A body or token the endpoint will not take (422) | edge | The answer carries `support_email` |
| The session has ended (401) | fails properly | Sign-in, with no address and no report |
| No answer within 10 seconds | fails properly | "That didn't go through. Try again." with no report |
| The confirm-email, suspended, own-listing and limit panels | edge | No report, because no bid was sent |
| An error from any other endpoint | edge | No `support_email` in the answer |
## Notes
Needs STR-25 and STR-26.
`refusal` in `main.py` adds the address, never an area package or a dependency (rule 25 of `rules/fastapi.md`). The front end shows the report only when the answer carries it (rule 19 of `rules/nextjs.md`).
Open bugs this story fixes: BUG-116, BUG-183 and BUG-120. The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.
