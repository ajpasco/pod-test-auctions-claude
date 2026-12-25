# STR-63: Watchlist, My bids and My listings follow their lots live, 24 a page
Requirements: REQ-21, REQ-7, REQ-2, REQ-5
Visible: yes
Product: yes
Files: api/app/routers/watches.py, api/app/routers/my_bids.py, api/app/routers/my_listings.py, api/app/listings/watches.py, api/app/listings/my_listings.py, api/app/auctions/my_bids.py, api/app/schemas/watches.py, api/app/schemas/my_bids.py, api/app/schemas/my_listings.py, api/app/schemas/pages.py, api/tests/listings/test_watches.py, api/tests/listings/test_my_listings.py, api/tests/auctions/test_my_bids.py, api/openapi.json, web/lib/api/generated/**, web/lib/api/watches.ts, web/lib/api/my-bids.ts, web/lib/api/my-listings.ts, web/components/watch-heart/**, web/components/my-bids/**, web/components/my-listings/**, web/components/pager/**, web/app/(account)/watchlist/**, web/app/(account)/my-bids/**, web/app/(sell)/my-listings/**, web/e2e/watchlist.spec.ts, web/e2e/my-bids.spec.ts, web/e2e/my-listings.spec.ts
## What
- On [Watchlist](../docs/mockup.html#b-watch), [My bids](../docs/mockup.html#b-mybids) and [My listings](../docs/mockup.html#s-list), every lot's price, bid count, status and time left update within 1 second.
- Each shows 24 lots a page, with next and previous pages.
- While the connection is down, prices are marked as last known.
- For one release, each endpoint without `page` still answers with every lot, so a front end rolled back by one release keeps working.
## Out of scope
A profile's listings (STR-64). Changing the labels or empty states.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| 30 watched lots | works | 24 on the first page, 6 on the next, with previous and next |
| A bid on a lot on the second page of Watchlist | works | Its price and bid count change within 1 second |
| Outbid while on My bids | works | The label turns from Leading to Outbid within 1 second |
| A bid on the seller's listing while on My listings | works | Its price and bid count change within 1 second |
| A Scheduled listing opens while on My listings | edge | It turns Live, still with no bid count until its first bid |
| A lot closes while on My bids | edge | Won or Lost, without the page-load label in between |
| Each endpoint called without `page` | edge | Every lot, as before |
| Each endpoint with `page` | works | 24 lots and `total` |
| A page past the last | edge | An empty page with the right `total` |
| The connection drops | fails properly | Prices marked as last known, then caught up |
| A bidder with 101 live lots | edge | Live standing and outbid notices for the 100 ending soonest |
| Another account asks for someone's lists | fails properly | It gets only its own |
## Notes
Needs STR-21, STR-29, STR-31, STR-38 and STR-39.
No page follows more than 24 lots and the banner's three (rule 23 of `rules/nextjs.md`).

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
