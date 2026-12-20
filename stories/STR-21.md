# STR-21: My listings
Requirements: REQ-2
Visible: yes
Product: yes
Files: api/app/routers/my_listings.py, api/app/listings/my_listings.py, api/tests/listings/test_my_listings.py, web/app/(sell)/my-listings/**, web/components/my-listings/**, web/components/listing-published/**, web/lib/features/my-listings.ts, web/lib/api/my-listings.ts, web/e2e/my-listings.spec.ts
## What
- A seller opens [My listings](../docs/mockup.html#s-list) from the profile menu and sees every listing they published: photo, title, status, price and bid count, with time left or start time.
- Each title opens the lot.
- With none, the page says ["You haven't listed anything yet."](../docs/mockup.html#s-list-empty) with **Sell an item**.
- **See my listings** on the published dialog leads here.
## Out of scope
**Edit** (STR-22), **Cancel** (STR-23) and **Order** (STR-43).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Seller with one listing in each status | works | Each shows its own status, price and bid count |
| New account | edge | The empty message and button |
| A draft not published | edge | Not listed here |
| Another account calls the API | fails properly | It gets only its own listings |
| Signed-out visitor | fails properly | Asked to sign in |
| API down | fails properly | The shared message with a way to try again |
## Notes
Needs STR-14.
Every title is styled as a link (BUG-5).
