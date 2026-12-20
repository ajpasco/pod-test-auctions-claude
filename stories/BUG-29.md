# BUG-29: Near $1,000,000 the lowest next maximum passes the limit

Severity: low
Category: prd

Found by: .pod/reports/STR-13-review-20261219T220314Z.md

- At a price of $999,900 the lowest next maximum is $1,000,400, above the $1,000,000 limit in REQ-3 AC9. A range message built from it would read backwards.
- See `api/app/auctions/price.py:50` and `web/lib/verify/price.ts:39`. Both follow REQ-3 AC5 as written, and nothing calls them yet.
- The PRD does not say what the message shows there.

Fix: settle the message before STR-24 enforces the limit.

Also, a leader whose own maximum is $1,000,000 cannot raise it, whatever the price is.

Settled by the founder on 2026-12-20: the price rule stays, and REQ-3 AC9 gives a message for each case. STR-24 adds them to the API and STR-25 to the bid form.
