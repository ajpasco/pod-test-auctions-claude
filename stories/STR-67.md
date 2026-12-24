# STR-67: Catalog heading, Filters and sort
Requirements: REQ-28, REQ-6, REQ-14
Visible: yes
Product: yes
Files: web/components/catalog-controls/**, web/components/catalog/**, web/components/lot-card/**, web/components/watch-heart/**, web/components/dialog/**, web/components/icon/**, web/styles/tokens.css, web/app/(public)/page.tsx, web/e2e/filters.spec.ts, web/e2e/browse.spec.ts
## What
- On the [browse page](../docs/mockup.html#b-browse), "Live auctions" has a decorative red live icon after it. At the right of that line sit **Filters**, with a sliders icon, and a sort menu reading "Ending soon" by default with the five sorts.
- **Filters** opens a panel with **Show**, lowest price and highest price, **Apply** and **Clear filters**. It is closed when the page opens, and the rules and messages of REQ-6 AC2 apply.
- While a filter in the panel is set, the button counts them, such as "Filters · 1". Category chips are not counted.
- At 740 pixels and below, **Filters** and the sort menu sit on one line under the heading, and the panel opens full width.
- Visitors and signed-in users get the same controls on every view. A card's heart is a white circle about 36 pixels across, about 13 pixels in from the photo's corner, with a 44-pixel target.
## Out of scope
The category list and chips (STR-68).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Open the browse page | works | Heading with its icon, **Filters** and "Ending soon" on one line; the panel closed |
| The live icon to a screen reader | edge | Not announced |
| Each of the five sorts | works | The cards reorder, and the address keeps the sort |
| Show Live, lowest $100, **Apply** | works | Matching lots and "Filters · 2" |
| Pick a category chip as well | edge | The count stays at 2 |
| A lowest price above the highest, or not a number | fails properly | "Enter a lowest price below the highest." and nothing is applied |
| **Clear filters** | works | Every panel filter cleared and "Filters" alone |
| Cameras and a highest price of $2,600 | works | Only the Hasselblad 500C/M |
| Reload with filters in the address | edge | The same results and count, the panel closed |
| 390 pixels wide | edge | **Filters** and sort on one line under the heading; the panel full width; Escape closes it |
| A visitor and a signed-in user on the Closed view | edge | The same controls |
| A card's heart | edge | About 36 pixels, 13 in from the corner, 44-pixel target, and it does not open the lot |
## Notes
Needs STR-15, STR-18 and STR-38.
The sort menu is a native `<select>` styled as a pill. Every new colour and size is a variable in `styles/tokens.css` (rule 13 of `rules/nextjs.md`).

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

Open bugs this story fixes: BUG-204, BUG-205, BUG-155, BUG-99, BUG-108. The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.
