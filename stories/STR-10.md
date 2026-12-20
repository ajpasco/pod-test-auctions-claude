# STR-10: Add photos to a listing
Requirements: REQ-2
Visible: yes
Product: yes
Files: api/app/routers/listing_photos.py, api/app/listings/photos.py, api/app/listings/drafts.py, api/app/listings/due.py, api/app/storage.py, api/local/storage.py, api/tests/listings/test_photos.py, web/app/(sell)/sell/**, web/components/photo-picker/**, web/lib/features/sell.ts, web/lib/api/listing-drafts.ts, web/lib/api/listing-photos.ts, api/app/routers/listing_drafts.py, api/app/listings/errors.py, api/pyproject.toml, api/uv.lock, web/e2e/sell-photos.spec.ts
## What
- A confirmed seller chooses **Sell** and gets a private draft on [Sell an item](../docs/mockup.html#s-sell), starting with its photos.
- They add 1 to 8 JPEG, PNG or HEIC photos of up to 10 MB each, see each one appear, and can remove any.
- A wrong file shows ["Use JPEG, PNG or HEIC files up to 10 MB."](../docs/mockup.html#s-errors)
- The browser uploads to a signed address. The worker checks the real type and size, deletes a file outside the limits, and makes WebP copies 400, 800 and 1,600 pixels wide without the camera's location data.
- An unconfirmed seller sees "Confirm your email to bid or sell." with **Send again**.
## Out of scope
The other fields (STR-11) and publishing (STR-14).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Add a JPEG, a PNG and a HEIC | works | Three photos appear, each with three WebP copies |
| A PDF, and an 11 MB JPEG | fails properly | The message, and no upload address |
| A text file renamed `.jpg`, sent straight to the signed address | fails properly | The task deletes it and the picker shows the message |
| 8 photos, then a 9th | edge | The 9th is refused with "Add 1 to 8 photos." |
| Photo with a location in its data, and one taken sideways | edge | Copies hold no location and stand upright |
| Remove a photo and reload | works | It stays gone, and the order of the rest is kept |
| Another account adds to or reads this draft | fails properly | Refused |
| Upload fails midway | fails properly | "That didn't go through. Try again." and the other photos stay |
| Run the resize task twice | edge | The same copies, and one row |
## Notes
Needs STR-8.
**Add photos** keeps one look with and without an error (BUG-5).
