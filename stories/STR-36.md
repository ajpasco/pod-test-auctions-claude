# STR-36: Verify a bid by its receipt
Requirements: REQ-3, REQ-10
Visible: yes
Product: yes
Files: api/app/routers/receipts.py, api/app/log/receipts.py, api/tests/log/test_receipts.py, web/app/(public)/verify/**, web/components/receipt-check/**, web/components/bid-receipt/**, web/components/bid-log/**, web/lib/features/verify.ts, web/lib/api/receipts.ts, api/app/log/errors.py, web/e2e/verify-bid.spec.ts, web/lib/verify/checks.ts, web/tests/verify.test.ts, tools/verifier/**
## What
- Anyone opens [Verify a bid](../docs/mockup.html#v-verify) and enters a receipt code. A signed-in bidder can [pick a saved receipt](../docs/mockup.html#b-verify) instead.
- For a closed auction, [Receipt found](../docs/mockup.html#v-receipt) shows whether the fingerprint matches the log and the maximum matches its seal, marks the bid in the log, and says whether that bid won: "This bid won at $780." or "This bid did not win. Bidder 4 won at $780."
- For a live one, the [receipt](../docs/mockup.html#b-live-receipt) shows the bid number, recorded time, fingerprint check and time to close. Other maximums stay sealed.
- An unknown code stays in the field with "No receipt matches that code. Check it and try again."
- **Check receipt** on a bid's receipt opens this directly.
## Out of scope
Receipts saved outside the account.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Bid, then **Check receipt** | works | Bid number, time, fingerprint pass and time to close |
| Code from the Technics sale | works | Two passes, and the entry marked in its log |
| The winning code, and a losing code, from the Technics sale | works | "This bid won at $780."; "This bid did not win. Bidder 4 won at $780." |
| Code from an Unsold auction's log, or a live one | edge | Neither sentence: no one has won |
| Unknown code, and an empty field | fails properly | The unknown-code message; "Enter a receipt code." |
| Code with spaces around it or capital letters | edge | Found |
| Visitor enters another bidder's live code | edge | The entry is found, and its maximum stays sealed |
| Signed-in user with no bids | edge | No saved receipts list |
| Another account asks for someone's saved receipts | fails properly | It gets only its own |
| Code from a cancelled auction | edge | Found; the fingerprint passes and the maximum stays sealed |
| Receipt whose log entry was tampered with | fails properly | The failed check is shown |
## Notes
Needs STR-33.
Label the receipt code and space it from the row above (BUG-4).
The won or lost sentence is correction C-1 of the phase 2 PRD (REQ-10 AC6).

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

Open bugs this story fixes: BUG-227, BUG-225 and the View bid log part of BUG-181. The founder (2026-12-24, Opus 5.6 deciding for Allan, msg_3b000d9a3464): "Own both, don't just file them" (BUG-227 and BUG-225), and BUG-225 "must be fixed before anyone outside gets a copy: the README tells them to copy two folders, and that copy crashes on every run." `web/lib/verify/checks.ts`, `web/tests/verify.test.ts` and `tools/verifier/**` are in Files for these two. The View bid log part of BUG-181 (it fetches the log again instead of using the file being checked) was left to this story by the founder's ruling for STR-35 (msg_e65603c9485f). Fix each as its file in `stories/` says, with a test that fails first, and name each in the report.

Open bugs this story also fixes, for batch 12: BUG-95 (receipt codes in the bid log are not monospaced), BUG-165 (an unsold lot's closed entry has no "Unsold") and BUG-237 (the verifier's Unsold sentence; its dialog part is outside Files). The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
