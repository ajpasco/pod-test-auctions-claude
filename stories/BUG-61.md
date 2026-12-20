# BUG-61: A start time's message disappears while the time is still wrong

Severity: low
Category: prd
Workaround: choose Preview again.

Found by: .pod/reports/STR-11-review-20261220T035016Z.md, findings A and B

- Steps: on Sell, set a start outside the next 7 days and choose **Preview**, then choose another time outside them.
- Expected: the message stays until the start is right (REQ-2 AC1).
- Actual: the next autosave clears it (`web/components/listing-form/listing-form.tsx:119`). Preview still refuses the draft.
- `README.md:43` also says that a wrong value is never saved. A start outside the next 7 days is kept in the draft, and only Preview refuses it.

Fix: while the message shows, ask the API's preview again when the start changes. Keep the 7 day rule out of the front end. Correct the README sentence.
