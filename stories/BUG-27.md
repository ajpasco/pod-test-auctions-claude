# BUG-27: Records of wrong sign-in tries are never deleted

Severity: low
Category: prd

Found by: .pod/reports/foundation-batch-review-20261219T211628Z.md, finding 5, and .pod/reports/STR-3-review-20261219T204008Z.md, finding 2

- Each email tried leaves up to five rows in `rate_limits` (`api/app/accounts/sign_in.py:60-64`), whether or not it has an account. Only a right password removes a row, and only its own.
- The key is a plain SHA-256 of the email. The rows would outlast a deleted account, whose email REQ-15 AC2 says is erased. STR-51 does not mention them.

Fix: delete `sign-in:` rows over 30 minutes old in the accounts sweep (`api/app/accounts/due.py`). Do it before STR-51.
