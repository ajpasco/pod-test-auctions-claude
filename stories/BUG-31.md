# BUG-31: An invite can be sent after the admin is told it failed

Severity: low
Category: prd

Found by: .pod/reports/STR-6-review-20261219T220945Z.md, finding 2

- Steps: the invite is saved, then putting its email in the queue fails.
- Expected: the admin is told the truth about the invite.
- Actual: the admin sees "That didn't go through", but the sweep still sends the invite. Trying again sends a second. See `api/app/routers/admin_invites.py:21`.
- Unlikely: the queue uses the database that just saved the invite.

Fix: once the invite is saved, answer that it was sent, and leave a failed queueing to the sweep.
