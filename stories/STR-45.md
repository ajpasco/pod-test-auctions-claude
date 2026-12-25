# STR-45: Orders left unpaid after 48 hours
Requirements: REQ-8, REQ-7
Visible: yes
Product: yes
Files: api/app/payments/deadline.py, api/app/payments/due.py, api/app/payments/checkout.py, api/app/notify/messages/order_unpaid.py, api/tests/payments/test_deadline.py, web/components/order/**, api/app/payments/settle.py, api/app/payments/errors.py, api/local/stripe.py, web/e2e/unpaid.spec.ts, api/app/seed/closed.py, README.md, web/e2e/order.spec.ts
## What
- When 48 hours pass without payment, the order becomes Unpaid, for good.
- The [buyer's order](../docs/mockup.html#b-unpaid) says the time ended, that it can't be paid now and that admins can see it (BUG-112).
- The [seller's order](../docs/mockup.html#s-order-unpaid) says they can list the item again, and they get one [email](../docs/mockup.html#m-unpaid).
- Before marking it Unpaid, the app closes any open payment page and asks Stripe, so every payment completed before that close counts, even one whose event never arrived (REQ-8 AC9).
## Out of scope
The count on the profile page (STR-46), paying after the payment page is closed, and offering the item to the runner-up.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| 48 hours pass with no payment | works | Unpaid within about a minute, with one seller email |
| Paid in time, but the event never arrived | edge | Paid, not Unpaid |
| Paid on a page made in the last half hour, a minute after the deadline and before the sweep closes it | edge | Paid, not Unpaid |
| **Pay** after the deadline | fails properly | Refused, and no Stripe session is made |
| A payment page still open at the deadline | edge | It is closed, and nobody can pay on it |
| Stripe is down at the deadline | fails properly | It stays awaiting payment, and the next sweep settles it |
| Worker down at the deadline | edge | Settled on its first sweep |
| The sweep runs twice | edge | One change and one email |
| The unpaid email is turned off | edge | Not sent, and the order still changes |
## Notes
Needs STR-44.

Fix BUG-240 (one minute off `LONGEST`, and the total Stripe wait under the browser's 10 seconds with one shared client) and BUG-236 (the sample order must be payable as loaded). The founder's answer (Opus 5.6, for the founder, msg_5f5a9512dae0) gives both to this story and adds `api/app/seed/closed.py` to its Files.

For BUG-236, the founder's answer (Opus 5.6, for the founder, msg_065be83eba1b): move the Technics sale in `api/app/seed/closed.py` from 3 days ago to 1 day ago. That leaves about a day to pay and keeps it after the lamp (4 days ago), which `web/e2e/filters.spec.ts:170` relies on. Fix `README.md:77` and `:81`, which say "closed three days before", and drop the SQL workaround. Leave the locked `web/e2e/pay.spec.ts` unchanged: line 97 is only a comment, and the UPDATE at line 100 sets `pay_by_at` whatever the sample data says. Any new check for a payable sample order goes in this story's own new test. If a locked test fails after the change, stop and send the founder its name and the failure.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

Open bugs this story also fixes, for batch 12: BUG-216 (a stored Stripe session that no longer exists), BUG-218 (payment emails wait for the minute sweep) and BUG-238 (the README's catalog walk). The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.

The founder's answer for batch 12 (Opus 5.6, for the founder, msg_888c5af402b1):
- BUG-170 is part of this story and not optional under the drop rule, because the seller's Unpaid screen is this story's own work and would otherwise break the locked `web/e2e/order.spec.ts`. That file is added to Files.
- Change `order.spec.ts` in its own `Test-change: STR-43` commit, for the seller's Unpaid part only (lines 318-326): check the mockup's sentence, and check that "Owed to you" is gone. The Why quotes the mockup's #s-order-unpaid. The Paid checks above it stay as they are: a paid seller must still see "Owed to you".
- The deadline work comes first: a payment made in time must never end up Unpaid. BUG-216, BUG-236 and BUG-240 stay with this story. If it gets too big, drop BUG-238 first, then BUG-218.
