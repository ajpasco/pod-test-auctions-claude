# STR-44: Pay for an order in test mode
Requirements: REQ-8, REQ-7, REQ-11
Visible: yes
Product: yes
Files: api/app/routers/payments.py, api/app/routers/stripe_webhook.py, api/app/payments/checkout.py, api/app/payments/settle.py, api/app/payments/events.py, api/app/notify/messages/payment_received.py, api/local/stripe.py, api/tests/payments/test_payment.py, web/app/(account)/orders/**, web/components/order/**, web/lib/api/payments.ts, api/app/payments/due.py, api/app/payments/errors.py, api/pyproject.toml, api/uv.lock, web/e2e/pay.spec.ts
## What
- The buyer selects **Pay** on the [order](../docs/mockup.html#b-order) and pays by card on Stripe's page, in a sandbox. No real money moves, and card details never reach the app.
- Back in the app, the order says ["Confirming your payment"](../docs/mockup.html#b-confirming) until Stripe reports the result, then [Paid](../docs/mockup.html#b-paid).
- A declined or abandoned payment leaves the order waiting, with ["The payment didn't go through. Try again."](../docs/mockup.html#b-declined)
- The [buyer](../docs/mockup.html#m-paid) and the [seller](../docs/mockup.html#m-paid-seller) each get one email.
- A payment is recorded once, however often Stripe reports it.
## Out of scope
Refunds, payouts, real money and the 48-hour deadline (STR-45).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Pay with a good test card | works | Confirming, then Paid, with two emails |
| Declined card, and leaving the payment page | fails properly | Still awaiting payment, with the message |
| The same event three times, and events out of order | edge | Recorded once; $39 and $741 unchanged |
| Event with a bad or missing signature | fails properly | Refused, nothing changed |
| The event never arrives but the buyer returns | edge | The order still becomes Paid |
| **Pay** in two tabs | edge | One open Stripe session |
| The seller, a third account or a visitor calls **Pay** | fails properly | Refused |
| Suspended buyer pays | edge | It works |
| Stripe is down | fails properly | The shared message, and the order still waits |
| Read the database and logs after paying | edge | Only Stripe's references, no card details |
## Notes
Needs STR-43.
Locally, `api/local/stripe.py` stands in for Stripe's page, so this can be tried before the founder supplies sandbox keys. A run against a real sandbox waits for those keys.
Keep the header and item photo while confirming and after a failure (BUG-3).
Open bugs this story fixes: BUG-170 and BUG-177. The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.
