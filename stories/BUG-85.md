# BUG-85: Two bidding rules need finishing when later stories arrive

Severity: low
Category: prd
Status: fixed

Found by: .pod/reports/STR-24-review-20261220T160458Z.md, findings 1 and 2

- A retry's receipt shows the auction's current end time, and "extended" is always false (`api/app/auctions/bidding.py:236-238`). Nothing moves the end yet, so this is right today. Once STR-27 extends auctions, a retry would return a different receipt from the first.
- A bid already waiting for a lock when an admin suspends the account is still accepted, because `place` does not check again (`api/app/auctions/bidding.py:61`). Suspending is not built until STR-49, and the wait is normally milliseconds.

Fix: in STR-27, keep each bid's own end time and extension. In STR-49, check the suspension again under the account's lock.

Fixed by STR-49, PR #124 (901098c, 2026-12-25): `bidding.place` reads the suspension again under the account's lock, so a bid already waiting when the admin suspends is refused. The test fails without the check.
