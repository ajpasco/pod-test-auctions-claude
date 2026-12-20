# BUG-68: After a lost answer to Publish, Edit returns to a form that cannot save

Severity: low
Category: prd
Workaround: choose Publish again, which shows the same lot, or reload the page.

Found by: .pod/reports/STR-14-review-20261220T050257Z.md, finding 2

- If the answer to **Publish** is lost after the listing was published, choosing **Edit** returns to a form whose saves fail with "That draft isn't in your account." (`web/components/listing-preview/listing-preview.tsx:107`). Nothing is lost.
- It is read from the code, not reproduced.

Fix: when a save finds that the draft is already published, show the published listing.
