# BUG-40: The sample unused invite expires after five days and is not renewed

Severity: low
Category: test
Workaround: send a new invite.

Found by: .pod/reports/STR-9-review-20261219T232554Z.md, finding 2

- `api/app/seed/admin.py:44` gives the sample unused invite five days from loading. Running `bin/sample-data` again does not renew it, so line 39 of `README.md` is then untrue.
- Local sample data only.

Fix: renew the sample invite each time `bin/sample-data` runs.
