# STR-48: Admin removes a listing
Requirements: REQ-11, REQ-7, REQ-10
Visible: yes
Product: yes
Files: api/app/routers/admin_listings.py, api/app/admin/listings.py, api/app/auctions/cancelling.py, api/app/notify/messages/listing_removed.py, api/tests/admin/test_remove_listing.py, web/app/admin/listings/**, web/components/admin-listings/**, web/components/reason-dialog/**, web/components/bid-panel/**, web/lib/features/admin.ts, web/lib/api/admin-listings.ts, api/app/admin/actions.py, api/app/admin/errors.py, api/app/listings/lot_view.py, web/e2e/admin-listings.spec.ts
## What
- An admin finds a listing by title or lot number on [Listings](../docs/mockup.html#a-listings) and selects **Remove**.
- [The dialog](../docs/mockup.html#a-remove) says what will happen and needs a reason of up to 500 characters. The reason field says to leave out names and emails, because a reason cannot be changed.
- The auction is cancelled and [the page confirms it](../docs/mockup.html#a-removed). The public log records "Removed by an admin" with no reason. The reason goes only into the admin log (D-22).
- The [lot](../docs/mockup.html#b-cancelled) says an admin removed it, no one won and no payment is due. Its maximums stay sealed.
- The [seller](../docs/mockup.html#m-removed-seller) and [every bidder](../docs/mockup.html#m-removed) get one email, which gives no reason.
## Out of scope
Removing a closed lot, and undoing a removal. Telling anyone the reason by email.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Remove a live lot with 6 bids from 3 bidders | works | Cancelled; a last log entry "Removed by an admin"; one admin entry with the reason; 4 emails |
| Remove a scheduled lot with no bids | works | Cancelled, and only the seller gets an email |
| Read the public log, the saved log and the emails | edge | The reason appears in none of them |
| No reason, and 501 characters | fails properly | "Give a reason of up to 500 characters." and the text stays |
| The auction closes while the dialog is open | fails properly | Refused, and the result stands |
| A bid arrives at the same moment | edge | The bid is in the log before the cancellation, or is refused |
| Remove twice | edge | One cancellation and one set of emails |
| An ordinary account calls the API | fails properly | Refused |
| Search by lot number, part of a title, and nothing | edge | The right listings, or a plain message when none match |
| Reason with accents and quotes | edge | The admin log keeps it as typed, and the public log still verifies as unbroken |
## Notes
Needs STR-9, STR-23 and STR-28.
The phase 2 PRD keeps the reason out of the public log and the emails (REQ-11 AC4, D-22), because free text can carry a name.
Open bugs this story fixes: BUG-104. The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.
The founder (2026-12-24, Opus 5.6 deciding for Allan, msg_f3bc72dd7689): "YES. This follows the approved PRD and does not change it. STR-48 can resume." STR-48 may change the locked STR-23 test `api/tests/auctions/test_cancelling.py:266-282` on these conditions, verbatim: 1. Change only line 282. It becomes a check that the public entry has no 'reason'. Keep the other three assertions: status cancelled, kind cancelled, by admin. The test's name and docstring may be corrected to match. 2. Test the reason in admin_actions in STR-48's own new test, through the admin route. The locked test calls cancelling.cancel directly, which does not write admin_actions, so do not force it in there. 3. Its own commit, no app code: 'Test-change: STR-23 ...', with Why: citing REQ-11 AC4 and D-22, and To pass as written:. The normal story review still rules on it. 4. Do not rewrite log entries that already exist. The log is append-only and nothing is deployed.

The founder (2026-12-24, Opus 5.6 deciding for Allan, msg_62a8f7b29eb7), for the round after `.pod/reports/STR-48-qa-20261224T160604Z.md`: "STR-48: (a), one short round." Scope of the round, verbatim: 1. Add the lot's first photo to AdminListingOut and show it in every row, including the screen after Remove. Allow api/app/schemas/admin_listings.py as an addition to Files, with the reason. Nothing else outside Files. 2. Test first: a row with a photo, and a lot with no photo, which must still show a tidy row. Load the photos with the list, not one query per row. 3. Error above the hint may ride along if the change stays in this dialog. Leave the close button: it helps people and harms nothing. File it as low. 4. Review finding 1 (rows don't update live) stays filed. 5. The review and QA recheck cover this change and what it touches. If QA then comes back with only small visual differences, don't start another round. Send it to me.
