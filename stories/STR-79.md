# STR-79: Seven small mockup differences
Requirements: REQ-14, REQ-27, REQ-10, REQ-11, REQ-1
Visible: yes
Product: yes
Files: web/components/lot-dialog/**, web/components/lot-photos/**, web/components/dialog/**, web/components/bid-log/log-entry.tsx, web/components/confirm-email/confirm-link.tsx, web/components/featured-banner/**, web/components/catalog-controls/catalog-controls.tsx, web/e2e/filters-focus.spec.ts, web/e2e/lot-drawn.spec.ts, web/e2e/mockup-small.spec.ts
## What
- BUG-286: at 740 pixels and below the [lot](../docs/mockup.html#b-lot) dialog's scrolling part shows its scrollbar again where the browser draws classic scrollbars. Close is placed from the scrolling part's inner edge, so a scrollbar cannot push it off the photo.
- BUG-288: at 360×640, for a leading bidder with the bid form open, Watch and Close sit on the photo, not 4 pixels below it, and the photo is tall enough for them.
- BUG-291: a dialog with no close button keeps only the mockup's room at the right of its title. This applies to the four reason dialogs: [Remove a listing](../docs/mockup.html#a-remove), [Suspend](../docs/mockup.html#a-suspend), [Restore](../docs/mockup.html#a-restore) and [Remove a rating](../docs/mockup.html#a-rating-remove).
- BUG-295: on [Receipt found](../docs/mockup.html#v-receipt), the bid's row in "Its place in the bid log" reads "$790 maximum", as drawn, not "$790 Matches".
- BUG-296: "This link won’t work" has the curly apostrophe of [v-confirm-expired](../docs/mockup.html#v-confirm-expired).
- BUG-305: from 961 to about 980 pixels, the [banner](../docs/mockup.html#b-browse)'s title for the sample's first lot, "1989 Porsche 911 Turbo", fits on two lines, so the page does not drop when the banner arrives.
- BUG-307: the Filters panel's focus check leaves 6 pixels for the focus ring, the page's 3-pixel outline 3 pixels out, in the code and its comment and in the test.
## Out of scope
Any other screen. The bid history in the lot (STR-65), which builds after this story in the same files.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| The lot dialog at 740 and 390 with classic scrollbars shown | works | A scrollbar shows, and Close sits on the photo |
| The lot at 360×640, leading with the bid form open, and not leading | edge | Watch and Close on the photo in both; nothing overlaps |
| The four reason dialogs at 390 and 1280 | works | The title's right room matches a-remove, a-suspend, a-restore and a-rating-remove |
| Receipt found for a closed Technics receipt, at 1280 and 390 | works | "$790 maximum", matching v-receipt |
| An expired confirmation link | works | "This link won’t work" with a curly apostrophe, matching v-confirm-expired |
| The banner at 961, 965, 975 and 980, the featured call held and then let through | edge | A two-line title; the heading does not move when the banner arrives |
| The banner at 1280 and 1200 | works | Unchanged from b-browse |
| A control 5 to 6 pixels from the open Filters panel | edge | Focus there closes the panel, so no part of its ring is under it |
## Notes
Needs STR-66, STR-67, STR-73, STR-75, STR-77 and STR-78.
Closes BUG-286, BUG-288, BUG-291, BUG-295, BUG-296, BUG-305 and BUG-307: each bug gets its own `Status: fixed` when this story merges (Opus 5.6 for the founder, msg_e8e4f1d311a4, under the founder's mockup rule of 2026-12-25: "build BUG-286, 288, 291, 295, 296, 305 and 307 together as one small story in the next batch").
QA: for each bug, capture the app and the mockup at the widths above and cite both paths.
BUG-307: `web/e2e/filters-focus.spec.ts` is locked by BUG-297. Change its lines 82 and 92 with `Test-change: BUG-297`.
BUG-295: the PRD has no "Matches"; if the builder finds an acceptance criterion that asks for it, stop and say so, because then the mockup is the one to correct and the founder decides.
BUG-286: `web/e2e/lot-drawn.spec.ts:196` (Close on the photo at 360×640) keeps passing with classic scrollbars shown.
