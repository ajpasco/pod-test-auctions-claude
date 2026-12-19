# STR-3: Sign in and sign out
Requirements: REQ-1, REQ-16
Visible: yes
Product: yes
Files: api/app/routers/auth.py, api/app/accounts/passwords.py, api/app/accounts/sessions.py, api/app/accounts/sign_in.py, api/app/seed/accounts.py, api/tests/accounts/test_sign_in.py, web/app/(account)/sign-in/**, web/components/sign-in-form/**, web/components/site-header/**, web/components/site-menu/**, web/e2e/sign-in.spec.ts
## What
- A person enters their email and password on [Sign in](../docs/mockup.html#v-signin) and lands on the browse page. The header then shows their initials and the [profile menu](../docs/mockup.html#b-menu).
- A wrong email or password shows "That email and password don't match."
- After 5 wrong passwords in 15 minutes, sign-in for that email [pauses for 15 minutes](../docs/mockup.html#v-paused) with the PRD's message.
- **Sign out** in the profile menu ends the session on the server. A session also ends after 30 days.
- Sample accounts for a bidder, a seller and an admin can sign in locally.
## Out of scope
Password reset (STR-5), sign-up (STR-7) and the menu entries of features not built yet.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Right email and password | works | Lands on `/` signed in; the cookie is HttpOnly, Secure and SameSite=Lax |
| Wrong password, and an email with no account | fails properly | The same message for both, with similar timing |
| 5 wrong passwords, then the right one | fails properly | The pause message, and no sign-in |
| Wrong password on an unknown email 5 times | edge | It pauses the same way, so it reveals nothing |
| 15 minutes after the pause began | edge | Sign-in works again |
| Sign out, then reuse the old cookie | fails properly | 401 |
| Session 30 days old | edge | 401, and the page shows signed out |
| Sign in with a wrong Origin | fails properly | 403 |
## Notes
Needs STR-2.
Only hashes of session tokens are stored. Passwords use Argon2 through pwdlib.
"Forgot password?" appears with STR-5.
