# BUG-60: The 7 day start test fails for one hour a year

Severity: high
Category: deploy
Status: fixed

Found by: .pod/reports/STR-11-review-20261220T035016Z.md, finding C

- From 2 to 3 AM New York time, a week before the autumn clock change (next on Oct 31, 2027), "7 days and 2 minutes" falls in the repeated hour. The browser reads it as the first of the two, so the form accepts it and `web/e2e/sell-form.spec.ts:358` fails. CI then stops for that hour.
- The app is right. Only the test's margin is too small.

Fix: use a margin of over an hour past 7 days, such as `week + 62` minutes. The API test already covers 7 days and 1 minute exactly. The file is locked by STR-11, so the commit needs `Test-change: STR-11 <reason>` with `Why:` and `To pass as written:`.

Fixed in pull request #27 (717b8a2).
