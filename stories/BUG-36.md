# BUG-36: Joining again after a lost answer shows the expired page

Severity: low
Category: prd
Workaround: sign in with the new email and password.

Found by: .pod/reports/STR-7-review-20261219T224818Z.md, finding 3

- Steps: submit **Create your account** and lose the connection after the account is made but before the answer arrives. Submit again.
- Expected: the person learns that their account exists.
- Actual: the expired-invite page, because the invite is now used. See `web/components/join-form/join-form.tsx:34`.

Fix: have the expired page also offer **Sign in** to someone who has already joined.

Also, from .pod/reports/selling-batch-review-20261220T115427Z.md, finding 6: the new password form has the same fault (`web/components/password-reset/new-password-form.tsx:45`). If the answer is lost after the password is saved, it says "That didn't go through. Try again.", and trying again shows "This link has expired". Workaround: sign in with the new password. The founder accepted it for now and asked to fix both together.
