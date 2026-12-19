# BUG-37: A signed-out person who follows "Turn off" does not land on Settings

Severity: low
Category: prd
Workaround: open **Settings** from the profile menu.

Found by: .pod/reports/STR-40-review-20261219T224820Z.md, finding 1

- Steps: while signed out, follow the "Turn off" link in an email, then sign in.
- Expected: Settings opens, as the link promised.
- Actual: the browse page opens. See `web/app/(account)/settings/page.tsx:16`. JRN-8 and STR-3 send every sign-in to the browse page.

Fix: decide whether sign-in returns a person to the page they asked for. If so, allow only the app's own pages.
