# BUG-30: An email typed with a name in front gets past the account check

Severity: low
Category: prd

Found by: .pod/reports/STR-6-review-20261219T220945Z.md, finding 1

- Steps: an admin invites `Priya<priya@example.com>`, where priya@example.com has an account.
- Expected: refused as a malformed email.
- Actual: the pattern in `api/app/schemas/fields.py:35` accepts it, and it misses the account check at `api/app/accounts/invites.py:22`. The email service may then send an invite to someone who has an account.
- One `@` allows only one recipient. The loose pattern is older than STR-6.

Fix: refuse angle brackets and other characters an address cannot hold.
