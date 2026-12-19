# STR-8: Confirm an email address
Requirements: REQ-1
Visible: yes
Product: yes
Files: api/app/routers/email_confirmations.py, api/app/accounts/email_confirmation.py, api/app/accounts/sign_up.py, api/app/notify/messages/confirm_email.py, api/tests/accounts/test_email_confirmation.py, web/app/(account)/check-email/**, web/app/(account)/confirm-email/**, web/app/(public)/page.tsx, web/components/join-form/**, web/components/confirm-email/**, web/e2e/confirm-email.spec.ts
## What
- After joining, the person sees [Check your email](../docs/mockup.html#v-check) with **Send again**.
- The [email's](../docs/mockup.html#m-confirm) link works once, for 24 hours. It leads to the browse page, which says ["Your email is confirmed. You can bid and sell."](../docs/mockup.html#b-browse)
- A used or old link shows ["This confirmation link has been used or has expired."](../docs/mockup.html#v-confirm-expired) with **Send again**, which emails a new link.
- Until then, anything that bids or sells is refused by the server with "Confirm your email to bid or sell." The notice with **Send again** is one shared component that the sell page and the bid form use.
## Out of scope
The sell page and bid form themselves.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Join, then open the link | works | The browse page with the confirmed message; the account can pass the confirmed-email check |
| Link opened twice, or after 24 hours | fails properly | The expired page with **Send again** |
| **Send again**, then open the new link | works | A second email arrives and its link works |
| **Send again** from an old link while signed out | edge | A new email goes to that account, and its address is not shown |
| Made-up token, then **Send again** | fails properly | The same page and answer, and no email |
| Unconfirmed account calls a confirmed-only test route | fails properly | Refused with the PRD's message |
| Open the link in a browser with no session | edge | The email is confirmed, and the page offers sign-in |
## Notes
Needs STR-7.
