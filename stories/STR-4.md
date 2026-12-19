# STR-4: Emails that go out once
Requirements: REQ-7, REQ-16
Visible: no
Product: no
Files: api/app/notify/**, api/app/accounts/link_tokens.py, api/tests/notify/**, api/local/mail.py
## What
- A feature asks for an email by inserting a notification row in its own transaction. After the commit, a task sends it through Postmark. The minute sweep sends any row still waiting.
- Each person gets one email for each event, even when a task runs twice or a send is retried.
- A refused send is tried again. A send whose outcome is unknown for 10 minutes raises an alert and is never resent.
- An optional kind is skipped when the user turned it off. Invite, confirmation, reset, won, sold and listing-removed emails ignore those settings.
- For emails with a link, the send task makes the token, stores only its hash and puts it in the link.
- All emails share the layout of the [mockup's emails](../docs/mockup.html#m-invite).
## Out of scope
The text of each email, which comes with its feature, and the Settings page (STR-40).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Insert a row and commit | works | One message in `bin/sent-mail`, and `sent_at` is set |
| Roll the transaction back | fails properly | No message |
| Run the send task twice, and twice at once | edge | One message |
| Insert the same recipient, kind and subject twice | edge | One row and one message |
| Postmark refuses, then accepts | fails properly | The claim is cleared, and the retry sends once |
| Worker stops between the claim and the result | edge | After 10 minutes one alert, and no resend |
| Worker is down when the row is written | edge | The first sweep after it returns sends it |
| Optional kind turned off, and a required kind | edge | The first is not sent; the second is |
| Email with a link | works | Only the hash is stored; the token is in no log, task argument or Sentry event |
## Notes
Needs STR-1.
Tests use test-only kinds.
