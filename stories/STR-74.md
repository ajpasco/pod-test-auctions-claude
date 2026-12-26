# STR-74: Fields and selling forms as drawn
Requirements: REQ-1, REQ-2, REQ-9, REQ-11, REQ-13, REQ-14
Visible: yes
Product: yes
Files: web/components/field/**, web/components/reason-dialog/reason-dialog.tsx, web/components/rating-form/rating-form.tsx, web/app/(account)/join/**, web/components/join-form/**, web/components/listing-form/edit-listing.tsx, web/components/listing-form/edit-listing.module.css, web/components/listing-published/**, web/e2e/forms-drawn.spec.ts
## What
- BUG-33: on every form, while a field shows an error, the shared field hides its hint and puts the error directly under the field, as [Invite refused](../docs/mockup.html#a-invite-errors) draws it.
- BUG-228: where a hint stays beside an error, the error comes first and the hint follows, as [Remove a listing](../docs/mockup.html#a-remove) draws it. Two hints stay: each reason field's "Leave out names and emails." (REQ-11 AC3) and the rating comment's "Ratings are public and can’t be changed." (REQ-9 AC3).
- BUG-38: while **Create your account** shows errors, the "You've been invited…" line is hidden, as [Join, field errors](../docs/mockup.html#v-join-errors) draws it.
- BUG-121: a locked Start time reads like "Dec 20, 7:05 PM EST", from the shared `formatTime`, as [Edit a live listing](../docs/mockup.html#s-edit) draws it (REQ-13 AC2).
- BUG-125: the edit form has no hint under Title, Description or Location. Photos keeps its hint, and a live listing its one note under the locked fields, as s-edit draws them.
- BUG-71: in "Your listing is published", the status tag sits above the heading, as [Published](../docs/mockup.html#s-published) draws it.
## Out of scope
A select's arrow space with an error (BUG-21). Hints on a Scheduled listing's editable price and start, which no screen draws. The header (STR-69).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Invite `priya@example.com`, at 1280 and 390 | works | The error directly under Email, no hint, matching a-invite-errors |
| **Create your account** with wrong fields, at 1280 and 390 | works | Each error under its field; no hints and no invited line, matching v-join-errors |
| Remove a listing with no reason, at 1280 and 390 | works | The error under Reason, then its hint, matching a-remove |
| A 501-character rating comment | edge | The error, then the comment's hint |
| A wrong field is put right | edge | Its hint comes back |
| Edit a live listing with no bids, at 1280 and 390 | works | Start time like "Dec 20, 7:05 PM EST"; no hints under Title, Description or Location; matching s-edit |
| Publish for later, at 1280 and 390 | works | "Scheduled" above "Your listing is published", matching s-published |
| Publish now | edge | "Live" above the heading |
## Notes
Needs STR-2, STR-6, STR-7, STR-14, STR-22, STR-47 and STR-48.
Closes BUG-33, BUG-228, BUG-38, BUG-121, BUG-125 and BUG-71: each bug gets its own `Status: fixed` when this story merges.
QA: for each bug, capture the app and the mockup at 1280 and 390 and cite both paths.
No bug names a locked test to change. New tests go in `web/e2e/forms-drawn.spec.ts`.
STR-75 also changes `reason-dialog`; whichever builds second merges onto the other.
