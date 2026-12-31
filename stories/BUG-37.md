# BUG-37: A signed-out person who follows "Turn off" does not land on Settings

Severity: low
Category: prd
Status: fixed
Workaround: open **Settings** from the profile menu.

Found by: .pod/reports/STR-40-review-20261219T224820Z.md, finding 1

- Steps: while signed out, follow the "Turn off" link in an email, then sign in.
- Expected: Settings opens, as the link promised.
- Actual: the browse page opens. See `web/app/(account)/settings/page.tsx:16`. JRN-8 and STR-3 send every sign-in to the browse page.

Fix: decide whether sign-in returns a person to the page they asked for. If so, allow only the app's own pages.

To be fixed in STR-84 in final check step 3: the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card).

Fixed by PR #189 (STR-84), merged into batch/final-check as f6ecc5a: a signed-out person sent to sign in from Settings returns there. QA followed the real email's Turn off link to `/sign-in?next=%2Fsettings` and landed on Settings after signing in.
