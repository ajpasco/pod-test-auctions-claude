# STR-40: Choose which emails to get
Requirements: REQ-7
Visible: yes
Product: yes
Files: api/app/routers/email_settings.py, api/app/accounts/email_settings.py, api/tests/accounts/test_email_settings.py, web/app/(account)/settings/**, web/components/email-settings/**, web/lib/features/settings.ts, web/e2e/settings.spec.ts
## What
- A user opens [Settings](../docs/mockup.html#b-settings) from the profile menu and turns each optional email on or off: outbid, ending within 1 hour, lost, unsold, payment received, and a buyer who doesn't pay.
- **Save** shows "Saved". The page says that winning, selling and removed-listing emails are always sent.
- All are on for a new account.
## Out of scope
Deleting the account (STR-51), and the emails themselves.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Turn two off, save and reload | works | They stay off |
| Queue an email of a kind that is off, and of one that is on | works | Only the second is sent |
| Send "won: off" straight to the API | fails properly | Refused, and won emails still go out |
| Turn a kind off after its row was written but before it is sent | edge | Not sent |
| Saving fails | fails properly | The shared message, and the choices stay as ticked |
| Another account reads or changes these settings | fails properly | Refused |
## Notes
Needs STR-3 and STR-4.
Line the labels up (BUG-4).
