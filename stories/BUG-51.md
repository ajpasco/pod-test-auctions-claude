# BUG-51: A typed address can show "Your email is confirmed" to anyone

Severity: low
Category: prd

Found by: .pod/reports/members-batch-review-20261220T000604Z.md, finding 9

- Steps: signed out, open `/?email=confirmed`.
- Expected: no message without a confirmation.
- Actual: the confirmed message shows (`web/app/(public)/page.tsx:20`). The text is fixed and shows no data. STR-8's matrix asks for the message when there is no session.

Fix: show it only straight after a confirmation. Settle it with BUG-44.
