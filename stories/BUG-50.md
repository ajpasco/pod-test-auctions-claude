# BUG-50: The same test and API helpers are written again in each story

Severity: low
Category: test

Found by: .pod/reports/members-batch-review-20261220T000604Z.md, finding 7

- `runSql` and `checkScreens` are copied in five browser test files. The signed-in headers are built in three API test files and `add_admin` in two.
- `web/lib/api/admin-log.ts`, `email-confirmations.ts`, `email-settings.ts` and `invites.ts` each repeat the client, `no-store` and REQ-12's 10 seconds. Three form stylesheets repeat `.narrow` and `.actions`.
- No wrong behaviour. The test files are locked, so sharing the helpers needs a test change in each.

Fix: move each helper to one shared place before more stories copy them.
