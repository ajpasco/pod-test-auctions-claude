# STR-49: Admin suspends and restores accounts
Requirements: REQ-11
Visible: yes
Product: yes
Files: api/app/routers/admin_accounts.py, api/app/admin/accounts.py, api/tests/admin/test_accounts.py, web/app/admin/accounts/**, web/app/(sell)/sell/**, web/components/admin-accounts/**, web/components/reason-dialog/**, web/lib/features/admin.ts, web/app/admin/layout.tsx, web/lib/api/admin-accounts.ts, api/app/admin/actions.py, api/app/admin/errors.py, web/e2e/admin-accounts.spec.ts, api/app/auctions/bidding.py
## What
- An admin finds an account by display name or email on [Accounts](../docs/mockup.html#a-accounts).
- [Suspend](../docs/mockup.html#a-suspend) and [Restore](../docs/mockup.html#a-restore) each need a reason and go into the admin log.
- A suspended person can sign in and pay for what they won, but can't bid, sell, rate or invite, and sees "Your account is suspended."
- Their accepted bids stand, their Live listings continue, and their Scheduled listings are cancelled.
## Out of scope
Making someone an admin. Admins cannot suspend themselves.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Suspend a seller with a Live and a Scheduled listing | works | The first stays Live, the second is Cancelled, and one admin entry is written |
| The suspended person bids, sells and rates, on the page and through the API | fails properly | Each refused with the message |
| The suspended leader's auction closes | edge | They win, and can pay |
| Restore | works | They can bid again; the cancelled listing stays cancelled |
| A suspended admin sends an invite | fails properly | Refused |
| Suspend yourself | fails properly | Refused |
| No reason, and 501 characters | fails properly | The PRD's message, and the text stays |
| Suspend twice | edge | One entry |
| Search by part of a name, by email, and with no match | edge | The right accounts; the term is in the request's body, never its address |
| An ordinary account calls the API | fails properly | Refused |
## Notes
Needs STR-26, STR-44, STR-47 and STR-48.
Show emails in the normal typeface, not the one for receipt codes (BUG-5). Later ruling: the approved mockup decides this, so STR-75 sets them in the monospaced face (Opus 5.6 for the founder, msg_8202a9b08cab, under the founder's mockup rule of 2026-12-25).
Check the suspension again in `place`, under the account's lock, so that a bid already waiting when the admin suspends is refused (BUG-85).

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Open bugs to fix in this story: BUG-5 and BUG-85, above. Other open bugs that name its files are in other parts of them (BUG-6, BUG-90, BUG-93, BUG-128, BUG-180), and the founder kept BUG-222's close button, so they stay filed (checked 2026-12-25).
