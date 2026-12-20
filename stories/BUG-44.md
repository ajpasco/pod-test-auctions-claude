# BUG-44: No message after confirming while signed in to another unconfirmed account

Severity: low
Category: prd

Found by: .pod/reports/STR-8-review-20261219T233113Z.md, finding 4

- Steps: sign in to one unconfirmed account, then open the confirmation link of another.
- Expected: the person learns that the other address is confirmed.
- Actual: the browse page opens with no message (`web/app/(public)/page.tsx:20`). The usual message would be untrue for the account that is signed in.

Fix: show a message that names the confirmed address, or says which account it is for.
