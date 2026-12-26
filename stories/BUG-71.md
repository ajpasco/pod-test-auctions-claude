# BUG-71: The status tag sits below the heading in "Your listing is published"

Severity: low
Category: visual
Status: fixed

Found by: .pod/reports/STR-14-qa-20261220T050615Z.md, defect 2, and .pod/reports/STR-14-review-20261220T050257Z.md, finding 4

- Steps: publish a listing for a later time, then compare the dialog with the mockup's `s-published`.
- Expected: the status tag above the heading.
- Actual: below it, because the shared dialog always puts its title first (`web/components/listing-published/listing-published.tsx:19`).

Fix: let the shared dialog show a tag above its title.
