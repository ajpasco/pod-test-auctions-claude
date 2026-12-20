# STR-20: Featured auctions banner
Requirements: REQ-5, REQ-6, REQ-14
Visible: yes
Product: yes
Files: api/app/listings/featured.py, api/app/routers/featured.py, api/tests/listings/test_featured.py, web/app/(public)/page.tsx, web/components/featured-banner/**, web/lib/api/featured.ts, web/e2e/featured.spec.ts
## What
- The browse page opens with a [banner](../docs/mockup.html#v-browse) showing the three live auctions with the most bids, one at a time, with previous and next buttons.
- It shows the title, current bid, countdown and **View auction**, over the dark left side of the photo.
- At 670 pixels and below, the photo sits above the text on a dark background, and both buttons stay.
- It is hidden while searching, filtering or looking at closed lots.
## Out of scope
The heart (STR-38), live updates (STR-29) and choosing lots by hand.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Open browse with sample data | works | The lot with the most bids first; next and previous go through three |
| Search, filter or choose Closed, then clear | works | The banner goes and comes back |
| Two live lots, one, and none | edge | Two; one without buttons; no banner |
| Two lots with equal bids | edge | The same order on every load |
| The banner's API call fails | fails properly | The catalog still shows, with no banner |
| 12 minutes left on the dark banner | edge | The lighter red, at 4.5:1 or more |
| 1280 and 390 pixels | works | Text over the photo, then under it, with no sideways scroll |
## Notes
Needs STR-19.
