# STR-15: Browse live auctions
Requirements: REQ-6, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/lots.py, api/app/listings/browse.py, api/tests/listings/test_browse.py, web/app/(public)/page.tsx, web/app/(public)/loading.tsx, web/app/(public)/error.tsx, web/components/catalog/**, web/components/lot-card/**, web/components/pager/**, web/components/countdown/**, web/lib/features/browse.ts, web/lib/api/lots.ts, web/app/(public)/page.module.css, web/e2e/browse.spec.ts, web/e2e/frame.spec.ts
## What
- Anyone opens [Live auctions](../docs/mockup.html#v-browse) and sees cards with a photo, a ticking countdown, title, price and bid count, ending soonest first.
- The countdown follows the server's clock, even when the device's clock is wrong.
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
| Device clock 3 minutes fast, then 3 minutes slow | edge | The time left is within 1 second of the server's |
| API down | fails properly | The message, and **Try again** loads the page once it is back |
| 1440, 768 and 390 pixels | works | 4, 3 and 2 columns, with no sideways scroll |
| An 80-character title | edge | The card keeps its shape |
| Read the API's answer | edge | No email, user ID of a bidder, maximum or leader |
## Notes
Needs STR-14.
Today the countdown uses the device's clock once the page has loaded (`web/components/countdown/countdown.tsx`). The time the page took to load must not put it off by more than 1 second.
The countdown test in `web/e2e/frame.spec.ts` is locked and moves only the browser's clock, so it needs a `Test-change:` with its two lines. Keep its checks on the ticking and the red colour.
The local database `lotline_dev` is shared by every worktree and may hold sample lots from before BUG-67, which loading again does not correct. Before comparing with the mockup or counting lots, set `POD_DATABASE` to a new name and load the sample data there.
