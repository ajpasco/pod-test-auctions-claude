# STR-83: Answers carry what their pages need: live admin rows, the order's status, a real city and state, no rating for a deleted seller
Requirements: REQ-5, REQ-11, REQ-8, REQ-21, REQ-2, REQ-9, REQ-15, REQ-31
Visible: yes
Product: yes
Files: api/openapi.json, web/lib/api/generated/**, api/app/schemas/admin_listings.py, api/app/admin/listings.py, api/app/routers/admin_listings.py, web/lib/api/admin-listings.ts, web/components/admin-listings/**, api/app/listings/lot_view.py, api/app/schemas/lots.py, web/lib/api/lots.ts, api/app/auctions/my_bids.py, api/app/schemas/my_bids.py, web/lib/api/my-bids.ts, web/components/closed-result/**, web/components/my-bids/**, api/app/schemas/listings.py, api/app/listings/rules.py, web/components/listing-form/**, api/app/accounts/ratings.py, api/app/accounts/errors.py, api/app/schemas/orders.py, api/app/payments/orders.py, web/lib/api/orders.ts, web/components/order/**, web/components/rating-form/**, api/tests/admin/test_remove_listing.py, api/tests/listings/test_lot_view.py, api/tests/admin/test_admin_listings_live.py, web/e2e/admin-listings-live.spec.ts, api/tests/payments/test_order_status_links.py, web/e2e/settled-order-links.spec.ts, api/tests/listings/test_city_and_state.py, web/e2e/listing-city-and-state.spec.ts, api/tests/accounts/test_rate_deleted_seller.py, web/e2e/rate-deleted-seller.spec.ts
## What
- BUG-223 (audit item 5): on [Admin · Listings](../docs/mockup.html#a-listings) each row's price, bid count and status update within 1 second, as My listings does (REQ-5 AC1, "on every open page"); `AdminListingOut` gains `ends_at`, which `withLive` needs. The [Remove this listing?](../docs/mockup.html#a-remove) dialog uses the row's current values: "Dive watch, unsigned dial has 6 bids. The auction will be cancelled, and the seller and bidders will get an email." once a first bid arrives while it is open, never "the seller will get an email." alone.
- BUG-171 (item 15): the lot answer and `MyBidOut` return the order's status beside `order_id`. The winner's closed lot shows **Pay $780** ([b-won](../docs/mockup.html#b-won)) and [My bids](../docs/mockup.html#b-mybids) shows **Pay** only while the order awaits payment; once it is Paid or Unpaid both show **View order**, the emails' words ([m-paid](../docs/mockup.html#m-paid), [m-unpaid](../docs/mockup.html#m-unpaid)), which opens the order (REQ-8 AC1, AC4).
- BUG-390 (item 17): a location must be a city and state, up to 60 characters: anything else gets "Enter the item's city and state." beside the field (REQ-2 AC1 and its table; D-20, "listings have a required city and state"), in a draft, at publishing and in an edit before the first bid. "x" is refused; "Salem, OR" and "Minneapolis, MN" are accepted. Listings already saved keep their location.
- BUG-254 (item 25): once a Paid order's seller has deleted their account, the order shows no rating form, and the API refuses a rating for that order and saves nothing, so no rating is kept against the shared "Deleted user" (REQ-9 AC1, AC2; REQ-15 AC3, "Their closed listings show \"Deleted user\"").
## Out of scope
The bid panel (STR-81) and how it places `SoldResult`; only `closed-result` changes here. `web/lib/live.ts` (STR-82): the admin rows use `useLive` and `withLive` as they are. Sign-in returning to the order (STR-84). A compatibility exception: no `release-*` tag exists yet, so `api/compat-exceptions.txt` is not needed; if one exists when this is built, the location rule is a narrowing that REQ-31 needs recorded. Existing listings whose location is not a city and state are not changed.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-5 AC1: an admin has Listings open on lot 1277 and a bidder bids | works | Within 1 second the row's price, bid count and status move, with no reload (BUG-223) |
| REQ-11 AC1: the admin opens Remove on a lot with no bids, then its first bid arrives | works | The dialog says "has 1 bid" and "the seller and bidders will get an email." before Remove listing |
| REQ-11 AC1: Remove on a lot with no bids and none arrives | works | "the seller will get an email." as now |
| REQ-11 AC1: the lot closes while its row is shown | edge | The row's status moves to Sold or Unsold within 1 second |
| REQ-8 AC1: the winner opens lot 1254 and My bids while the order awaits payment | works | "Pay $780" on the lot and "Pay" on My bids (BUG-171) |
| REQ-8 AC1: the same after the payment is recorded | works | No Pay; "View order" on both, which opens the Paid order |
| REQ-8 AC4: the same after the order becomes Unpaid | fails properly | No Pay; "View order" on both, which opens "This order can't be paid now." |
| REQ-21 AC2: My bids with one won lot of each order status | edge | Each row shows Pay or View order by its own status |
| REQ-2 AC1: the location "x" in a draft, at publishing and in an edit before the first bid | fails properly | "Enter the item's city and state." beside Location, and nothing is saved (BUG-390) |
| REQ-2 AC1: the location "Salem, OR" | works | Saved, and shown on the lot as "Salem, OR" |
| REQ-2 AC1: an empty location, and one of 61 characters | fails properly | "Enter the item's city and state." as now |
| REQ-2 AC1: a city and state of exactly 60 characters | edge | Saved |
| REQ-9 AC1: Theo deletes his account, then Priya opens her Paid order | works | No rating form (BUG-254) |
| REQ-9 AC1: Priya's page, opened before the deletion, posts a rating | fails properly | Refused; no rating row is saved and no average changes |
| REQ-9 AC1: a Paid order whose seller still has an account | works | "Rate Theo Lindqvist" and its form, as now ([b-paid](../docs/mockup.html#b-paid)) |
## Notes
Needs none.
Closes BUG-223, BUG-171, BUG-390 and BUG-254: each bug gets its own `Status: fixed` when this story merges (the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card)).
This story holds every change to `api/openapi.json` and `web/lib/api/generated/**` in the batch, so the four items are together. Regenerate both from the API; no other story may change them.
`api/tests/admin/test_remove_listing.py` is locked by STR-48 and BUG-104; change the row at lines 455-464 to hold `ends_at` with `Test-change: STR-48` and a `Why:` line.
`api/tests/listings/test_lot_view.py` is locked by STR-16; change the `nobody` viewer at lines 159-168 with `Test-change: STR-16` and a `Why:` line, if the order's status goes in the viewer beside `order_id`.
The PRD gives no words for the refused rating; it is reached only from a page opened before the deletion. Use "This seller deleted their account, so they can't be rated." unless the orchestrator gives other words, and keep it in `api/app/accounts/errors.py`. The founder approved these words: asked whether "This seller deleted their account, so they can't be rated." is right for the refused rating, he said "yes" (2026-12-31 00:44 EST, relayed by Opus 5.6, msg_871fea278a67). STR-84 must not change that file.
QA: capture Admin Listings and the Remove dialog, the won lot and My bids for each order status, the Sell form's location message and the Paid order of a deleted seller, at 1280 and 390, beside a-listings, a-remove, b-won, b-mybids, s-errors and b-paid, and cite the paths.
