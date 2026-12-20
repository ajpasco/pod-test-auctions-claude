# BUG-41: Admin log times show no year

Severity: low
Category: prd
Workaround: the `<time>` element's `dateTime` holds the full date.

Found by: .pod/reports/STR-9-review-20261219T232554Z.md, finding 3

- Entries over a year old are ambiguous. See `web/components/admin-log/local-time.tsx:12`.
- This is the format REQ-13 AC2 gives, so the PRD would change too.

Fix: settle whether times over a year old, or from another year, show the year.
