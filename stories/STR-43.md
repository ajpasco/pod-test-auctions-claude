# STR-43: See an order
Requirements: REQ-8, REQ-7
Visible: yes
Product: yes
Files: api/app/routers/orders.py, api/app/payments/orders.py, api/app/listings/my_listings.py, api/app/auctions/my_bids.py, api/app/notify/messages/won.py, api/app/notify/messages/sold.py, api/app/seed/orders.py, api/tests/payments/test_orders.py, web/app/(account)/orders/**, web/components/order/**, web/components/my-bids/**, web/components/my-listings/**, web/components/closed-result/**, web/lib/api/orders.ts, api/app/listings/lot_view.py, api/app/payments/errors.py, web/e2e/order.spec.ts
## What
- The buyer opens their [order](../docs/mockup.html#b-order) from the won lot, My bids or the won email: item, seller, final price, status and deadline.
- The seller opens [theirs](../docs/mockup.html#s-order-wait) from My listings or the sold email, and also sees the 5% fee and the amount owed.
- Each status has its look: Awaiting payment, [Paid](../docs/mockup.html#s-order) and [Unpaid](../docs/mockup.html#b-unpaid).
- Nobody else can open an order.
## Out of scope
**Pay** (STR-44), the deadline (STR-45) and rating (STR-47).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Buyer opens the $780 order | works | Price, deadline and status, with no fee or amount owed, also not in the API's answer |
| Seller opens it | works | $39 fee and $741 owed |
| Each way in: lot, My bids, My listings and both emails | works | All open the same order |
| A third account, an admin and a visitor open it | fails properly | Not found, or asked to sign in |
| Each status, for buyer and seller | edge | The right words, with no status by colour alone |
| Suspended buyer | edge | They can still open it |
## Notes
Needs STR-21, STR-39 and STR-42.
Keep the place for **Pay** in view at 1280 by 720 and 390 by 700: make the photo smaller (BUG-1). Space the price rows from the line above (BUG-4).
