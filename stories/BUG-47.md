# BUG-47: The email link pages have too much space on a phone

Severity: low
Category: visual
Status: fixed

Found by: .pod/reports/STR-8-qa-20261219T233416Z.md, defect 2

- Steps: at 390 pixels wide, open a confirmation link after 24 hours, or **Check your email**.
- Expected: the icon 16 pixels from the top and the text 16 from the sides, as in the mockup's `v-confirm-expired`.
- Actual: 72 and 32 pixels.

Fix: use the mockup's phone spacing on both pages.
