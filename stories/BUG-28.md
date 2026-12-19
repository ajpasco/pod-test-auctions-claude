# BUG-28: The shared rate limiter can pass twice the limit around a window's end

Severity: low
Category: prd

Found by: .pod/reports/foundation-batch-review-20261219T211628Z.md, finding 7

- `api/app/accounts/rate_limits.py:12` counts in one window that starts with a key's first request. A full limit can pass just before the window ends and again just after, so 40 bids could pass within seconds where REQ-16 AC2 says 20 a minute.
- `api/app/accounts/sign_in.py:35-65` already keeps its own second limiter for this reason.
- It is not certain that the PRD means any 60 seconds rather than a fixed minute.

Fix: settle which is meant before STR-24 limits bids, then use one limiter for both.
