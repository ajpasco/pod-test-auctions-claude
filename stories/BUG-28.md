# BUG-28: The shared rate limiter can pass twice the limit around a window's end

Severity: low
Category: prd
Status: fixed

Found by: .pod/reports/foundation-batch-review-20261219T211628Z.md, finding 7

- `api/app/accounts/rate_limits.py:12` counts in one window that starts with a key's first request. A full limit can pass just before the window ends and again just after, so 40 bids could pass within seconds where REQ-16 AC2 says 20 a minute.
- `api/app/accounts/sign_in.py:35-65` already keeps its own second limiter for this reason.
- It is not certain that the PRD means any 60 seconds rather than a fixed minute.

Fix: settle which is meant before STR-24 limits bids, then use one limiter for both.

Also, from .pod/reports/members-batch-review-20261220T000604Z.md, finding 6: there are now three ways to count a limit. Invites count their own rows over any 24 hours (`api/app/accounts/invites.py:26-41`). Confirmation links use the shared window (`api/app/accounts/email_confirmation.py:33`), so 10 can go out within moments. Use one way for all.

Settled for bids by the founder on 2026-12-20: 20 bids in any 60 seconds (REQ-16 AC2). STR-24 gives bids a counter of their own. Still open: the shared limiter, which confirmation links and password resets use. Changing it needs BUG-72's timing checked again.

To be fixed in STR-84 in final check step 3: the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card).

Fixed by PR #189 (STR-84), merged into batch/final-check as f6ecc5a: at most 5 confirmation links and 5 reset links in any 60 minutes. QA built the six-in-60-minutes case across the old window's end: the sixth was refused with "You've asked for 5 links in an hour. Try again later." and no email, and one 60 minutes after the first was sent. Six reset requests sent exactly 5 emails.
