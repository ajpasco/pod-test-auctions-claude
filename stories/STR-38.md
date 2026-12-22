# STR-38: Watch lots
Requirements: REQ-7, REQ-6, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/watches.py, api/app/listings/watches.py, api/app/listings/browse.py, api/app/listings/lot_view.py, api/tests/listings/test_watches.py, web/app/(account)/watchlist/**, web/components/watch-heart/**, web/components/lot-card/**, web/components/featured-banner/**, web/components/lot-dialog/**, web/lib/features/watchlist.ts, web/lib/api/watches.ts, api/app/listings/featured.py, web/e2e/watchlist.spec.ts
## What
- A heart on every [card and the banner](../docs/mockup.html#b-browse), and on the [lot](../docs/mockup.html#b-lot), watches or unwatches it without opening it.
- The heart shows the same state everywhere at once and after a reload.
- [Watchlist](../docs/mockup.html#b-watch) lists the watched lots. [Empty](../docs/mockup.html#b-watch-empty), it says "Nothing saved yet. Select the heart on a lot to watch it." with a link to the live auctions.
- A signed-out visitor who selects a heart is asked to sign in.
## Out of scope
The ending-soon email (STR-41).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Filter to the Hasselblad, watch it, reload | works | The heart is on, and it is in Watchlist |
| Watch a lot shown on a card and in the banner | works | Both hearts change, and the lot does not open |
| Unwatch from Watchlist | works | It leaves the list |
| Visitor selects a heart | fails properly | Asked to sign in, nothing saved |
| The call fails | fails properly | The heart goes back, with the shared message |
| Two quick selections | edge | It ends as the last one asked |
| Watched lot that closed or was cancelled | edge | Still listed, with its status |
| Another account reads or changes this watchlist | fails properly | Refused |
| Keyboard and screen reader | edge | The name says "Watch" or "Stop watching" and the lot |
## Notes
Needs STR-16 and STR-20.
On a phone the heart and close button sit level and inside the photo (BUG-4).
Founder, 2026-12-22: the "That didn't go through. Try again." message is fixed for every width and title length at once, not one screen at a time. It wraps, it is never cut off, and it never covers the banner's arrows or a card's countdown. Before QA, the build checks it at 390, 768 and 1280 px with a 65-character title.
