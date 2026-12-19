# BUG-36: Joining again after a lost answer shows the expired page

Severity: low
Category: prd
Workaround: sign in with the new email and password.

Found by: .pod/reports/STR-7-review-20261219T224818Z.md, finding 3

- Steps: submit **Create your account** and lose the connection after the account is made but before the answer arrives. Submit again.
- Expected: the person learns that their account exists.
- Actual: the expired-invite page, because the invite is now used. See `web/components/join-form/join-form.tsx:34`.

Fix: have the expired page also offer **Sign in** to someone who has already joined.
