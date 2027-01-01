# STR-85: Lot photos keep their shape, Close and Back work, and five screen fixes
Requirements: REQ-14, REQ-27, REQ-5, REQ-29, REQ-6, REQ-28, REQ-11
Visible: yes
Product: yes
Files: web/components/lot-photos/**, web/components/photo-zoom/**, web/components/lot-dialog/use-close.ts, web/components/lot-dialog/lot-dialog.module.css, web/components/dialog/**, web/components/outbid-notice/**, web/components/catalog-controls/**, web/components/profile/**, web/components/featured-banner/**, web/e2e/zoom-photo-shape.spec.ts, web/e2e/lot-back-close.spec.ts, web/e2e/lot-close-zoom-scroll.spec.ts, web/e2e/outbid-notice-header.spec.ts, web/e2e/filters-clear-typed.spec.ts, web/e2e/rating-remove-title.spec.ts, web/e2e/featured-photo-subject.spec.ts
## What
- BUG-146 (audit item 24): the lot's photo and [Zoom](../docs/mockup.html#b-zoom) keep each photo's own shape, so the whole of a portrait or wide photo can be seen, and dragging or the arrow keys reach every part of it enlarged (REQ-14 AC4, "dragging or the arrow keys move around it"). 4:3 is kept only until the photo loads; a loaded photo is centred.
- BUG-91 (item 27): Close and Escape on a lot opened in its own tab, or reached again with the browser's Back, always close it: they go back only when there is an earlier page in this tab, and otherwise open the start page (REQ-14 AC4, "Each lot has its own web address"; REQ-14 AC5, "Escape closes it").
- BUG-393 (item 52): on a phone, Close stays clear of Zoom and the photo's other buttons at every scroll position of the lot, as at the top ([b-suspended](../docs/mockup.html#b-suspended), [s-lot](../docs/mockup.html#s-lot); REQ-14 AC4, "Watch, close, zoom and the photo buttons never overlap").
- BUG-141 (item 29): at 390 the outbid notice leaves the header's account button, the bell and the menu reachable, on every page, with one notice or two (REQ-5 AC5; REQ-29 AC8). On the lot it still sits above the dialog, clear of it and its Close, as now.
- BUG-230 (item 34): **Clear filters** in the Filters panel empties the lowest and highest prices, removes "Enter a lowest price below the highest." ([b-filter-error](../docs/mockup.html#b-filter-error)) and any Show value not yet applied, and closes the panel, even when the address does not change (REQ-28 AC3, REQ-6 AC2).
- BUG-331 (item 48): on a profile, the [Remove this rating?](../docs/mockup.html#a-rating-remove) dialog's title is the dialog's 32-pixel bold title, not the profile's 14-pixel grey caption; the profile's own captions, Listings included, keep their style (REQ-11 AC1).
- BUG-391 (item 49): from 671 pixels up, the featured photo fills the whole banner, its left side darkens under the copy, and the subject stays clear on the right (REQ-27 AC1), as [v-browse](../docs/mockup.html#v-browse) and [b-browse](../docs/mockup.html#b-browse) draw the whole car. The banner stays about 350 pixels tall at 1,200 (REQ-27 AC6) and at 670 and below keeps the whole 4:3 photo above the copy (REQ-27 AC7).
## Out of scope
`web/components/lot-dialog/lot-dialog.tsx` (STR-81): Close is wired through `use-close.ts`, which this story changes alone. The bid form and panel (STR-81). The lot card's 4:3 photo on the catalog (`web/e2e/browse.spec.ts:290`), which stays. The bell panel's placement (REQ-23 AC10), which stays.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-14 AC4: a lot with a 3:4 portrait photo, on the lot and in Zoom | works | The whole photo shows; dragging and the arrow keys reach its top and bottom (BUG-146) |
| REQ-14 AC4: a lot with a 16:9 wide photo in Zoom | edge | The whole width can be reached |
| REQ-14 AC4: the 4:3 sample photos | works | Unchanged |
| REQ-14 AC4: open a card in a new tab, close the lot, press Back, then Close | works | The lot closes and the start page shows (BUG-91) |
| REQ-14 AC5: the same, then Escape | works | The lot closes |
| REQ-14 AC4: choose Sign in on a lot opened in its own tab, then Back, then Close | edge | The lot closes |
| REQ-14 AC4: a lot opened from the catalog, then Close | works | Back to the catalog where it was, as now |
| REQ-14 AC4: at 390×844 and 390×1000, scroll lot 1268 by 197 pixels and to the end, as a suspended bidder and as its seller | works | Close and Zoom never overlap, and Zoom's centre selects Zoom (BUG-393) |
| REQ-14 AC4: the same lot at the top, and at 1280 | works | As now, apart; at 390 Close stays clear of the bid history (`web/e2e/lot.spec.ts:378`) |
| REQ-5 AC5: at 390, an outbid notice on Settings | works | The account button opens its menu while the notice shows (BUG-141) |
| REQ-29 AC8: at 390, two notices | edge | The account button, the bell and the menu can still be selected |
| REQ-5 AC5: an outbid notice with a lot open, at 390 and 1280 | works | Above the dialog and clear of its Close, as `web/e2e/outbid.spec.ts` checks now |
| REQ-28 AC3: on `/`, type 500 and 100, Apply, then Clear filters | works | Both fields empty, no message, and the panel closed (BUG-230) |
| REQ-28 AC3: pick a Show value without applying it, then Clear filters | edge | Show back to its default |
| REQ-6 AC2: Clear filters from an applied address | works | As now, the address cleared |
| REQ-11 AC1: an admin opens Remove on a rating on Theo's profile, at 1280 and 390 | works | "Remove this rating?" in the dialog's 32-pixel bold title (BUG-331) |
| REQ-11 AC1: the profile's own captions and its Listings heading | works | Unchanged, 14 pixels and grey |
| REQ-27 AC1: the three featured lots at 1280 | works | The whole subject shows on the right, as v-browse draws it, and the photo fills the banner (BUG-391) |
| REQ-27 AC6: the banner at 1,200 | works | About 350 pixels tall, the first row of cards showing in a 750-pixel window |
| REQ-27 AC7: the banner at 670 and 390 | edge | The whole 4:3 photo above the copy, as now |
## Notes
Needs none.
Closes BUG-146, BUG-91, BUG-393, BUG-141, BUG-230, BUG-331 and BUG-391: each bug gets its own `Status: fixed` when this story merges (the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card)).
No existing test is expected to change. These must keep passing: `web/e2e/featured.spec.ts:240-255` (the photo fills the banner at 1280, 4:3 at 670 and 390), `web/e2e/browse.spec.ts:290`, `web/e2e/lot.spec.ts:378`, `web/e2e/lot-drawn.spec.ts:196` and `web/e2e/outbid.spec.ts:240-268`. If one must change, stop and say which line and why.
If "fills the whole banner" and "the subject stays clear" cannot both hold for a photo, stop and ask: the PRD wins over the mockup, and neither half is dropped without the founder's words. The founder answered for this story: asked whether showing the whole photo on the right with a blurred, darkened copy of it filling the rest of the banner counts as "the photo fills the whole banner", the founder said "1. Yes — accept the blurred-fill featured banner as built (keeps full subject sharp + readable copy)." (2026-12-31 03:01 EST, relayed by Opus 5.6, msg_fcce6032f4fb). Keep the blurred fill.
BUG-331 names `web/e2e/profile.spec.ts`; its check goes in the new `web/e2e/rating-remove-title.spec.ts` instead, so no locked file changes. Use a class on the captions, as BUG-331's last note says.
QA: capture Zoom with a portrait photo, the scrolled phone lot, the phone notice on Settings, the cleared panel, the rating removal dialog and the featured banner at 1280 and 390, beside b-zoom, b-suspended, s-lot, b-filter-error, a-rating-remove and v-browse, and cite the paths.
