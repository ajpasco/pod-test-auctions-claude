# STR-5: Reset a forgotten password
Requirements: REQ-1
Visible: yes
Product: yes
Files: api/app/routers/password_resets.py, api/app/accounts/password_reset.py, api/app/notify/messages/password_reset.py, api/tests/accounts/test_password_reset.py, web/app/(account)/forgot-password/**, web/app/(account)/reset-password/**, web/components/password-reset/**, web/components/sign-in-form/**, web/app/(account)/sign-in/**, web/lib/api/password-resets.ts, api/app/accounts/errors.py, api/app/accounts/sessions.py, api/app/accounts/sign_in.py, web/e2e/password-reset.spec.ts
## What
- **Forgot password?** on the sign-in page opens [Reset your password](../docs/mockup.html#v-forgot). Any email gets the same answer: "If that email has an account, a reset link is on its way."
- The [email](../docs/mockup.html#m-reset) links to [Choose a new password](../docs/mockup.html#v-reset), typed twice. The link works once, for 1 hour from the request.
- A used or old link shows ["This link has expired"](../docs/mockup.html#v-reset-expired) with a button for a new one.
- Saving the password signs the account out everywhere, ends any sign-in pause and leads to sign-in.
- The first admin, who has no password, sets one this way.
## Out of scope
Changing a password while signed in, which the PRD does not ask for.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Ask, open the link, set a password, sign in | works | The new password works and the old one does not |
| Ask for an unknown email | fails properly | The same message, and no email |
| Link used twice, or opened after 1 hour | fails properly | "This link has expired" with a button |
| Passwords of 11 characters, or that differ | fails properly | Each message beside its field, and the link still works |
| Reset with two other sessions open | edge | Both sessions get 401 |
| Reset during a sign-in pause | edge | Sign-in works at once |
| Account made by the seed, with no password | edge | It can set one and sign in |
## Notes
Needs STR-3, STR-4 and STR-7.
The token is a query value on the page, and the page posts it in the request body.
Show the Lotline header on every page reached from an email (BUG-3).
