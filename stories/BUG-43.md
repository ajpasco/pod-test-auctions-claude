# BUG-43: An old link's page says an email is coming when the limit stopped it

Severity: low
Category: prd
Workaround: wait an hour, then ask again.

Found by: .pod/reports/STR-8-review-20261219T233113Z.md, finding 3

- STR-8 added a limit of 5 new confirmation links an hour for each account. The founder kept it on 2026-12-20, and REQ-1 AC3 now names it.
- Past the limit, an old link's page still says that a new email is on its way (`api/app/accounts/email_confirmation.py:56`). This is deliberate, so that a made-up link looks the same.

Fix: reword the page so that it is true in both cases, without showing which links are made up.
