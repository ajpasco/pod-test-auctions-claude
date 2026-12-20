# BUG-81: Loading the sample data twice in a row can fail at random

Severity: medium
Category: test
Workaround: run the command again.

Found by: .pod/reports/BUG-79-review-20261220T151617Z.md, finding 2; .pod/reports/BUG-79-fix-20261220T150627Z.md, "Nearby, not fixed"

- `bin/sample-data:15` stops its stand-in for R2 without waiting for it to exit. The next run can find the old one still answering, start none of its own, and then get "Connection refused".
- The fix agent saw this once; four more back-to-back runs passed. The script supports the cause, but nobody has reproduced it on purpose.
- `api/tests/test_seed.py:67-70` and `api/tests/auctions/test_opening.py:422-461` load twice in this way, so they could fail at random, here or on GitHub.

Fix: wait for the stand-in to exit before the script ends. Prove it with many back-to-back runs before and after.
