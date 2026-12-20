# BUG-63: A half-typed start year stops the whole draft from saving

Severity: low
Category: prd
Workaround: finish the year.

Found by: .pod/reports/STR-11-review-20261220T035016Z.md, finding F

- If another field is refused while the start year is outside 2000 to 2999, the second save is refused too (`api/app/listings/rules.py:33`). The seller sees one general message, and nothing is saved until the year is finished.
- It is read from the code, not reproduced.

Fix: keep the start's last saved value in the second save as well.
