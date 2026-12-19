# BUG-21: Long text in a select with an error runs under the arrow

Severity: low
Category: visual

Found by: .pod/reports/STR-2-qa-20261219T194318Z.md, defect 1

- Steps: at 390, give a select with an error a long chosen option.
- Expected: 36 pixels kept for the arrow.
- Actual: 11 pixels, so they overlap. See `.pod/screenshots/STR-2/qa-select-error-390.png`.
- Cause, from the STR-2 review: the error rule's padding in `web/components/field/field.module.css:32-33` overrides the 36 pixels at line 52.

From .pod/reports/foundation-batch-review-20261219T211628Z.md: this becomes high once a built screen shows the overlap. Today only the test-only parts page does.
