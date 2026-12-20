# BUG-49: A person can join as "Deleted user"

Severity: low
Category: prd

Found by: .pod/reports/members-batch-review-20261220T000604Z.md, finding 2

- Steps: join with the display name `Deleted user` or `someone`.
- Expected: refused, because the app uses those words itself.
- Actual: accepted by `api/app/accounts/names.py:8-16`. The admin log shows the same words for a deleted account and an expired invite, so "Suspended Deleted user" can mean a live account. REQ-15 AC3 will show them on listings and ratings too.

Fix: refuse the app's own labels in `check_display_name`, in any letter case.
