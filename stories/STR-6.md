# STR-6: Admin invites a person
Requirements: REQ-1, REQ-11, REQ-16
Visible: yes
Product: yes
Files: api/app/routers/admin_invites.py, api/app/accounts/invites.py, api/app/accounts/due.py, api/app/admin/actions.py, api/app/notify/messages/invite.py, api/tests/admin/test_invites.py, web/app/admin/layout.tsx, web/app/admin/invites/**, web/components/admin-header/**, web/components/invite-form/**, web/lib/features/admin.ts, web/e2e/admin-invites.spec.ts
## What
- An admin opens **Admin pages** from the [profile menu](../docs/mockup.html#a-main-menu) and sees the [admin header and menu](../docs/mockup.html#a-menu).
- On [Invite a person](../docs/mockup.html#a-invite) they enter an email. The person gets an [invite email](../docs/mockup.html#m-invite) with a link that works once, for 7 days.
- [Refusals](../docs/mockup.html#a-invite-errors) show beside the field or form: a bad email, an email that has an account, or more than 20 invites in a day.
- The invite is written to the admin log, pointing to the invite and never holding the address. The address is erased when the invite expires.
## Out of scope
Using the invite (STR-7) and reading the admin log (STR-9).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Admin invites a new email | works | One email with a link, one admin action, and "Invite sent to …" |
| Empty or malformed email | fails properly | "Enter an email like name@example.com." and the text stays |
| Email with an account, in another letter case | fails properly | "That person already has an account." |
| 20th and 21st invite in a day | edge | The 20th goes out; the 21st shows the PRD's message and sends nothing |
| Visitor or ordinary user opens the page or calls the API | fails properly | Refused, with nothing written |
| Sweep after 7 days | edge | The address is gone and the invite cannot be used |
| Read the `admin_actions` row | edge | It holds no email or name |
## Notes
Needs STR-3 and STR-4.
