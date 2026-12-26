# BUG-38: The invited line stays on the join form when fields are wrong

Severity: low
Category: visual
Status: fixed

Found by: .pod/reports/STR-7-qa-20261219T225108Z.md, defect 2

- Steps: open an invite link and submit **Create your account** with wrong fields.
- Expected: no "You've been invited…" line, as in the mockup's `v-join-errors`.
- Actual: the line stays above the fields.

Fix: hide the line while the form shows errors.
