# BUG-82: My listings wraps "EST" on a phone, and shows "0 bids" on scheduled lots

Severity: low
Category: prd
Status: fixed

Found by: .pod/reports/STR-21-review-20261220T155857Z.md, finding 3

- At 390 pixels, "EST" in a scheduled lot's start time wraps to a second line (`web/components/my-listings/my-listings.tsx:58`).
- Scheduled lots show "0 bids". The mockup leaves the bid count out there; STR-21's test matrix asks for one in every status. On 2026-12-20 the founder chose the mockup: a scheduled lot shows no bid count (REQ-2 AC6).

Fix: keep the time and its zone on one line at 390 pixels. Leave the bid count out on scheduled lots, and change the locked STR-21 test that expects "0 bids" there (`web/e2e/my-listings.spec.ts:88`), citing REQ-2 AC6.

Re-rated 2026-12-25 by `guides/defects.md` as written (Allan's GO, msg_e64a36a38ad4): visual to prd, severity unchanged. "0 bids" on a Scheduled listing breaks REQ-2 AC6 ("A Scheduled listing shows no bid count"), and the guide says to use the category that describes the harm. Screens: `.pod/screenshots/STR-21/qa2-statuses-phone.png` against `.pod/screenshots/STR-21/qa2-mockup-s-list-phone.png`. The EST wrap is wrapping, not cut-off content.
