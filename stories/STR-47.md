# STR-47: Rate the seller
Requirements: REQ-9, REQ-11
Visible: yes
Product: yes
Files: api/app/routers/ratings.py, api/app/accounts/ratings.py, api/app/payments/orders.py, api/tests/accounts/test_ratings.py, web/app/(account)/orders/**, web/components/order/**, web/components/rating-form/**, web/lib/api/ratings.ts, api/app/accounts/errors.py, web/e2e/rate.spec.ts
## What
- Once an order is Paid, the [buyer](../docs/mockup.html#b-paid) can rate the seller once: 1 to 5 stars and a comment of up to 500 characters if they like.
- The form says ratings are public and can't be changed.
- Without stars, it shows ["Choose 1 to 5 stars."](../docs/mockup.html#b-rate-error)
- After posting, the order shows [the rating given](../docs/mockup.html#b-rated), and it is on the seller's profile.
- The seller rates no one: their paid order has no rating form (founder, 2026-12-21).
## Out of scope
Editing or deleting a rating, and removal by an admin (STR-50).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Buyer posts 5 stars with a comment | works | The order says so, and the seller's profile and average change |
| The seller opens the paid order, or calls the API to rate the buyer | fails properly | No form, and the API refuses |
| No stars | fails properly | The message, and the comment stays |
| Comments of 500 and 501 characters | edge | The second shows "Keep the comment to 500 characters." |
| Rate twice, or double click | edge | One rating |
| Order awaiting payment or Unpaid | fails properly | No form, and the API refuses |
| A third or a suspended account calls the API | fails properly | Refused; the suspended one sees "Your account is suspended." |
| A comment with HTML in it | edge | Shown as plain text |
## Notes
Needs STR-43 and STR-46.
Show stars, not numbered boxes (BUG-5).

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

Open bugs this story fixes, for batch 12: BUG-172 (the buyer's Paid order shows a photo the mockup leaves out). The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
