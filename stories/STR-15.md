# STR-15: Browse live auctions
Requirements: REQ-6, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/lots.py, api/app/listings/browse.py, api/tests/listings/test_browse.py, web/app/(public)/page.tsx, web/app/(public)/loading.tsx, web/app/(public)/error.tsx, web/components/catalog/**, web/components/lot-card/**, web/components/pager/**, web/lib/features/browse.ts, web/lib/api/lots.ts, web/app/(public)/page.module.css, web/e2e/browse.spec.ts
## What
- Anyone opens [Live auctions](../docs/mockup.html#v-browse) and sees cards with a photo, a ticking countdown, title, price and bid count, ending soonest first.
- There are 24 to a page, with previous and next.
- The catalog has 4 columns from 961 pixels, 3 from 741 and 2 at 740 and below.
- While it loads, [placeholder cards](../docs/mockup.html#b-loading) show. If it cannot load, ["We couldn't load auctions. Try again."](../docs/mockup.html#b-load-failed) has a **Try again** button.
## Out of scope
Opening a lot (STR-16), search and filters (STR-18, STR-19), the banner (STR-20), hearts (STR-38) and live updates (STR-29).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Visitor opens the page with sample data | works | 12 live lots, ending soonest first |
| 24 lots, then 25 | edge | One page, then two, with the right buttons disabled |
| Page number past the end, or not a number | fails properly | The last page or the first, with no error |
| Drafts, scheduled, closed and cancelled lots exist | edge | None is listed here |
| API down | fails properly | The message, and **Try again** loads the page once it is back |
| 1440, 768 and 390 pixels | works | 4, 3 and 2 columns, with no sideways scroll |
| An 80-character title | edge | The card keeps its shape |
| Read the API's answer | edge | No email, user ID of a bidder, maximum or leader |
## Notes
Needs STR-14.
