# STR-22: Edit a listing before its first bid
Requirements: REQ-2
Visible: yes
Product: yes
Files: api/app/routers/listings.py, api/app/listings/editing.py, api/app/auctions/scheduling.py, api/tests/listings/test_editing.py, web/app/(sell)/my-listings/**, web/components/my-listings/**, web/components/listing-form/**, web/components/photo-picker/**, web/lib/api/listings.ts, api/app/listings/photos.py, api/app/listings/errors.py, api/app/auctions/errors.py, web/e2e/edit-listing.spec.ts
## What
- A seller chooses **Edit** on a listing with no bids and changes it on [Edit listing](../docs/mockup.html#s-edit), with the same rules and messages as a new one.
- A Scheduled listing can change everything. Once Live, the starting price, start and length are locked, and the page says why.
- If a bid arrived first, the change is refused with ["This auction has a bid, so it can't be changed."](../docs/mockup.html#s-edit-refused)
## Out of scope
Cancelling (STR-23).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Change the title of a Live listing with no bids | works | The lot and search show the new title |
| Change the start of a Scheduled listing | works | It opens at the new time |
| Send a new price for a Live listing straight to the API | fails properly | Refused, nothing changed |
| A bid exists when the change is saved | fails properly | The PRD's message, and the listing is as it was |
| A bid and an edit arrive at the same moment | edge | Either the edit is saved before the bid, or it is refused |
| The listing goes Live while its edit form is open | edge | The locked fields are refused with the reason, and the typed text stays |
| Another seller edits it | fails properly | Refused |
| Remove every photo and save | fails properly | "Add 1 to 8 photos." |
## Notes
Needs STR-16, STR-19 and STR-21.
A published listing's photos can change here for the first time. The start page, the lot page and My listings must all cope with a first photo that is not ready yet (BUG-93).
