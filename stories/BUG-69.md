# BUG-69: Closing the preview while publishing can hide a failure

Severity: low
Category: prd
Workaround: choose Preview, then Publish again.

Found by: .pod/reports/STR-14-review-20261220T050257Z.md, finding 3

- If the seller presses Escape or **Close** while publishing and it then fails, the preview closes with no message (REQ-12 AC1, `web/components/listing-preview/listing-preview.tsx:47`). The draft is kept.
- It is read from the code, not reproduced.

Fix: keep the preview open until the answer arrives, or show the message on the form.
