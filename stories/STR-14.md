# STR-14: Publish a listing and open it on time
Requirements: REQ-2, REQ-10
Visible: yes
Product: yes
Files: api/app/routers/listing_drafts.py, api/app/auctions/scheduling.py, api/app/auctions/opening.py, api/app/auctions/clock.py, api/app/seed/listings.py, api/tests/auctions/test_opening.py, web/components/listing-preview/**, web/components/listing-published/**, web/lib/api/listing-drafts.ts, api/app/listings/drafts.py, api/app/listings/errors.py, api/app/auctions/errors.py, api/app/seed/photos/**, web/e2e/publish.spec.ts
## What
- **Publish** on the [preview](../docs/mockup.html#s-preview) makes the listing public and shows [Your listing is published](../docs/mockup.html#s-published) with its lot number and status.
- A listing set to start later is Scheduled. The worker opens it at its start, by the database clock. One set to **Now** is Live at once.
- Opening writes the log's first entry: starting price, start, end, and the seller's marker for that auction, which is bidder number 0.
- Sample data adds the mockup's 12 live lots and one scheduled lot, through these same functions.
## Out of scope
Seeing the lot (STR-16), My listings (STR-21) and bids on the sample lots (STR-24).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Publish with **Now** | works | Live, with one lot number and one opened entry |
| Publish for a later time | works | Scheduled, with no log entry; Live within 1 second of its start |
| Worker down at the start time | edge | It opens on the worker's first pass, and its end is its full length after the recorded start |
| Publish twice, or double click | edge | One auction and one lot number |
| Two workers reach one start together | edge | One opened entry |
| Set start passed while the preview was open | fails properly | "Choose a time within the next 7 days." and the draft stays |
| Publish a draft with a photo still being checked or refused | fails properly | Refused with a message, and the draft stays |
| Publish another account's draft, or while unconfirmed or suspended | fails properly | Refused |
## Notes
Needs STR-11 and STR-12.
