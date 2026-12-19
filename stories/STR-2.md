# STR-2: Page frame and shared parts
Requirements: REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/styles/**, web/app/layout.tsx, web/app/(public)/layout.tsx, web/app/(public)/page.tsx, web/app/error.tsx, web/app/not-found.tsx, web/components/button/**, web/components/field/**, web/components/dialog/**, web/components/message/**, web/components/tag/**, web/components/empty-state/**, web/components/countdown/**, web/components/site-header/**, web/components/site-menu/**, web/lib/format.ts, web/lib/messages.ts, web/lib/api/client.ts, web/tests/format.test.ts, web/tests/client.test.ts, web/e2e/support/**, web/e2e/frame.spec.ts
## What
- The start page has the Lotline header and menus of [Browse](../docs/mockup.html#v-browse) and [Menu](../docs/mockup.html#v-menu), showing only features that are ready.
- From 961 pixels, navigation is in the header. Below that it is in a menu.
- Buttons, fields, dialogs, messages, tags and empty states look and behave as in [Shared parts](../docs/mockup.html#parts), in light and dark, with the Geist font the app ships.
- Dialogs are at most 472 pixels wide (970 for a lot) and 90% of the visible height, scroll inside, hold keyboard focus and close with Escape.
- Prices, times and time left read as REQ-13 says. A countdown ticks each second and turns red below 15 minutes.
- A call that fails, or gets no answer in 10 seconds, shows "That didn't go through. Try again." and keeps what was typed.
## Out of scope
Search, sign-in, lot cards and any feature page.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Header at 1280, 768 and 390 | works | Navigation inline at 1280, in a menu at 768 and 390, with no sideways scroll |
| Format 123450, 12950000 and 50 cents | works | $1,234.50, $129,500 and $0.50 |
| Format one time for New York and Los Angeles | works | "Dec 20, 7:05 PM EST" and "Dec 20, 4:05 PM PST" |
| Time left at exactly 1 day, 1 hour, 1 minute and 0 | edge | 1d 0h, 1h 0m, 1m 00s and 0s, as each unit changes |
| Countdown at 15:00 and 14:59 | edge | Red only at 14:59 |
| Call that fails, and one with no answer for 10 seconds | fails properly | The shared message shows and the typed value stays |
| Tab through the menu and a dialog, then press Escape | works | Focus is visible and held, and returns to the control that opened it |
| Reduced motion and dark setting on | edge | No movement; every text pair is at least 4.5:1 |
| Unknown address | fails properly | A not-found page with a link to the auctions |
## Notes
Needs STR-1.
Set the features shown in tests by a test-only list. `web/e2e/support/` holds one screen check (sideways scroll, 44-pixel targets, names, contrast) that every later visible story runs on its screens.
The menu keeps the header's links and search while open, unlike the mockup (BUG-3). A focused card or field outline must not cross its text (BUG-5).
