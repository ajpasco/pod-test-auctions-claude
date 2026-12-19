# STR-7: Join by invite
Requirements: REQ-1, REQ-11
Visible: yes
Product: yes
Files: api/app/routers/sign_up.py, api/app/accounts/sign_up.py, api/tests/accounts/test_sign_up.py, web/app/(account)/join/**, web/components/join-form/**, web/e2e/join.spec.ts
## What
- The invite link opens [Create your account](../docs/mockup.html#v-join): display name, email, password and password again.
- Each field shows its message from the PRD's table when empty or wrong, as in [Join, field errors](../docs/mockup.html#v-join-errors).
- A good form creates the account and signs the person in.
- A used or expired link shows ["This invite link has been used or has expired. Ask for a new one."](../docs/mockup.html#v-join-expired)
- Using the invite erases the invited address and links the invite to the new account.
## Out of scope
Confirming the email (STR-8). The email typed need not match the invited one.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Valid invite and valid fields | works | Account made and signed in; the invite is used and its address erased |
| Each field empty, then wrong | fails properly | Its message beside it; the other fields keep their text |
| Name or email taken, in another letter case | fails properly | "That name is taken. Try another." or "That email already has an account. Sign in instead." |
| Link used, expired, or with a made-up token | fails properly | The expired-invite page, and no account |
| Two people submit one link at the same moment | edge | One account; the other gets the expired page |
| Names of 1, 2, 30 and 31 characters, and one with a hyphen | edge | Only 2 and 30 pass |
| Passwords of 12, 128 and 129 characters | edge | Only 12 and 128 pass |
## Notes
Needs STR-6.
Show the Lotline header on the expired page too (BUG-3).
