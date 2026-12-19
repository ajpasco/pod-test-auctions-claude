# BUG-42: "This link won't work" shows after a confirmation that worked

Severity: low
Category: prd
Workaround: carry on; the address is confirmed.

Found by: .pod/reports/STR-8-review-20261219T233113Z.md, finding 2

- Steps: open a confirmation link and lose the connection after it is saved but before the answer arrives. Choose **Try again**.
- Expected: the person learns that their email is confirmed.
- Actual: "This link won't work", because the link is now used. See `web/components/confirm-email/confirm-link.tsx:42`.

Fix: when the signed-in account is already confirmed, say so instead.
