# BUG-45: Send again keeps failing after another tab changes the session

Severity: low
Category: prd
Workaround: reload the page.

Found by: .pod/reports/STR-8-review-20261219T233113Z.md, finding 5

- Steps: leave **Check your email** open, sign out and in again in another tab, then choose **Send again** in the first.
- Expected: a new link is sent, or the page says to reload.
- Actual: it fails each time, because the page holds the old session's token. See `web/components/confirm-email/send-again.tsx:18`. The settings form does the same.

Fix: on `wrong_csrf_token`, refresh the page's session and ask the person to try again, in one shared place. See also BUG-26.
