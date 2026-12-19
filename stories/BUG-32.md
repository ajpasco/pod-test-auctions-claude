# BUG-32: "Try again tomorrow" can be wrong the next morning

Severity: low
Category: prd

Found by: .pod/reports/STR-6-review-20261219T220945Z.md, finding 3

- The invite limit covers any 24 hours (`api/app/accounts/invites.py:37`). After 20 invites at 5 PM, a try at 9 AM the next day is still told "Try again tomorrow."
- REQ-16 AC2 does not say whether a day is a calendar day or any 24 hours. This reading never allows more than 20.

Fix: settle which is meant, then change the limit or the message. Settle it with BUG-28.
