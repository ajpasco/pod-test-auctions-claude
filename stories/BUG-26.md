# BUG-26: An old sign-in tab reports success without checking the password

Severity: low
Category: prd

Found by: .pod/reports/foundation-batch-review-20261219T211628Z.md, finding 4, and .pod/reports/STR-3-review-20261219T204008Z.md, finding 3

- Steps: open the sign-in page in two tabs. Sign in as one person in the first. In the second, enter another person's email with any password.
- Expected: a message that someone is already signed in.
- Actual: the browse page opens, still signed in as the first person, with no message. The API answers `wrong_csrf_token`, and `web/components/sign-in-form/sign-in-form.tsx:33` treats that as success.
- Nothing new is exposed: the first account was already open in that browser, and the header shows its initials.

Fix: have the form say who is already signed in. A locked test (`web/e2e/sign-in.spec.ts:132`) fixes today's behaviour, so it needs a test change.
