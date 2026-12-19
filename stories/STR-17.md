# STR-17: Look through and zoom photos
Requirements: REQ-14
Visible: yes
Product: yes
Files: web/components/lot-photos/**, web/components/photo-zoom/**, web/components/lot-dialog/**, web/e2e/photos.spec.ts
## What
- A lot with several photos shows the first, its place ("1 of 4") and previous and next buttons, as on the [lot](../docs/mockup.html#v-lot).
- **Zoom** opens the current photo [enlarged in its own dialog](../docs/mockup.html#b-zoom) with the same buttons.
- Dragging or the arrow keys move around the enlarged photo.
- Closing zoom returns to the lot on the same photo.
## Out of scope
Swiping and pinching, which the PRD does not ask for.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Next and previous through 4 photos | works | The photo and "2 of 4" change together |
| Next on the last photo, previous on the first | edge | It wraps round, and the place stays right |
| Lot with one photo | edge | No place and no previous or next; zoom still works |
| Zoom, drag and arrow keys | works | The view moves and stops at each edge |
| Escape in zoom | edge | Only zoom closes, and focus returns to its button |
| A photo fails to load | fails properly | Its text description shows and the buttons still work |
| 1280 and 390 pixels | edge | Close, zoom and photo buttons never overlap, and each is at least 44 pixels |
## Notes
Needs STR-16.
