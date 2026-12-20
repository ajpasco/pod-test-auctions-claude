# BUG-39: A suspended admin sees "didn't go through" on the admin log

Severity: low
Category: prd

Found by: .pod/reports/STR-9-review-20261219T232554Z.md, finding 1

- Steps: open the admin log as a suspended admin.
- Expected: "Your account is suspended."
- Actual: the shared "didn't go through" page. See `web/app/admin/log/page.tsx:24`. Access is still refused.
- Nobody can be suspended until STR-49.

Fix: show the suspended message on every admin page. Do it with STR-49.
