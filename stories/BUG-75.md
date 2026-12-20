# BUG-75: The older reset timing test no longer slows anything

Severity: low
Category: test

Found by: .pod/reports/BUG-72-review-20261220T083042Z.md, finding 5

- `api/tests/accounts/test_password_reset.py:517-522` slows `rate_limits.count`, which the endpoint no longer calls, so the test would pass without the half-second minimum. The newer test at line 646 checks that minimum for all three kinds of email.

Fix: slow a step that the endpoint still runs, or remove the older test, with `Test-change:`, `Why:` and `To pass as written:` lines.
