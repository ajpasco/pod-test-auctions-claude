# BUG-82: My listings wraps "EST" on a phone, and shows "0 bids" on scheduled lots

Severity: low
Category: visual

Found by: .pod/reports/STR-21-review-20261220T155857Z.md, finding 3

- At 390 pixels, "EST" in a scheduled lot's start time wraps to a second line (`web/components/my-listings/my-listings.tsx:58`).
- Scheduled lots show "0 bids". The mockup leaves the bid count out there; STR-21's test matrix asks for one in every status. The founder decides which is right.

Fix: keep the time and its zone on one line at 390 pixels. Change the bid count only if the founder picks the mockup.
