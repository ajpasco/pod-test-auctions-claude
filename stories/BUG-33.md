# BUG-33: A field's hint stays between the field and its error

Severity: low
Category: visual
Status: fixed

Found by: .pod/reports/STR-6-qa-20261219T221231Z.md, defect 1

- Steps: on **Invite a person**, invite `priya@example.com`, or type a malformed email.
- Expected: the error sits directly under the field and the hint is gone, as in the mockup's `a-invite-errors`.
- Actual: the hint stays between the field and the error. The shared `web/components/field/field.tsx` does this, so every field with a hint is affected.

Fix: hide the hint while the field shows an error.
