role: batch-review
story: members
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-20T00:06:04Z
finished: 2026-12-20T00:14:21Z
exit: 0
tokens: input=42 cached=3396997 cache_write=284397 output=48387
turns: 89
cost_usd: 7.17
verdict: pass
commits:
tests:
screenshots:
---
Batch review of `members`: STR-6, STR-7, STR-8, STR-9, STR-13 and STR-40. There is no critical or high `fix` finding, and all three locked-test changes are valid. Three `fix` findings go to the backlog (one medium, two low), one finding is for the founder, and six are set aside.

This role is read-only, so I ran nothing. Findings come from the diff file, the trusted stories, rules, PRD and mockup, the story review and QA reports, and the worktree files the diff calls. Line numbers are lines of the new files.

**Test changes**

- **7cde089 (STR-40, on STR-0's `web/e2e/settings.spec.ts`): valid.** Only lines are added: four imports and one new `describe` block. Nothing skips, returns early or deselects a test.
- **e2de99f (STR-40, on STR-3's `web/e2e/sign-in.spec.ts`): valid.** The one loosened check, a single Tab to Sign out, is named. The new loop still needs one Tab for each entry, with Sign out last. Passing the old test needs Sign out first or Settings left out, against the mockup's `b-menu` and STR-40.
- **7b9bcee (STR-8, on STR-7's `web/e2e/join.spec.ts`): valid.** Two address checks now expect `/check-email`, and no check is lost. Only a form that still leads to `/` passes the old tests, and STR-8 and JRN-1 step 3 forbid that.

**Fix**

1. STR-6, STR-7, STR-8 · `api/app/accounts/email_confirmation.py:22-37`, with `api/app/notify/postmark.py:57`, `api/app/tasks.py:54-58` and `api/app/notify/due.py:24-28`: an address Postmark refuses can now use up the error allowance (add to BUG-17)
Label: fix
Severity: medium
Category: prd
Problem: BUG-17 was filed when no real email existed. This batch adds the first two.
- Any 4xx answer from Postmark is retried, reported to Sentry when the job fails, and started again by the next sweep.
- A confirmation row never ends, because an account's address cannot be changed. Each **Send again** adds another row, up to 5 an hour.
- At BUG-17's rate of about 22 reports a day for each row, 11 rows from two hours of **Send again** pass the plan's 5,000 errors a month. Real alerts could then be lost (REQ-16 AC9).
- An invite to such an address is retried for 7 days, until the sweep erases the address.
- The loose email pattern (BUG-30) lets malformed addresses reach Postmark.
Reason: over 70% likely, because every step is in the code. I did not run Postmark; that it answers 4xx for a malformed or previously bounced address is from its documented behaviour. Nothing is deployed, so it stays medium.
Fix: report each refused row once, as BUG-17 says, and stop retrying a confirmation once its link has expired. Do it before the first release.

2. STR-7, STR-9 · `api/app/accounts/names.py:8-16`, with `api/app/admin/log_view.py:78-82` and `web/components/admin-log/admin-log.tsx:17`: a person can join as "Deleted user"
Label: fix
Severity: low
Category: prd
Problem: the name rule allows any letters with single spaces, so "Deleted user" and "someone" pass. The admin log uses exactly those words for a deleted account and an expired invite, so "Suspended Deleted user" can mean a live account. REQ-15 AC3 will show the same words on listings and ratings.
Reason: certain from the code. It gives no access, so it is low.
Fix: refuse the app's own labels in `check_display_name`, in any letter case.

3. STR-7, STR-8, STR-9 · `stories/BUG-35.md`: fixed in this batch but not marked
Label: fix
Severity: low
Category: prd
Problem: `README.md:7` now lists joining by invite, which is all BUG-35 asks. The file has no `Status: fixed` line, which `guides/defects.md` requires once a fix merges.
Reason: certain.

**Founder**

4. STR-8 · `api/app/accounts/email_confirmation.py:18-19` and `api/app/accounts/errors.py:111-116`: a limit and wording the PRD does not have
Label: founder
Severity: low
Category: prd
Problem: the builder added a limit of 5 new confirmation links an hour for each account, with the message "You've asked for 5 links in an hour. Try again later." REQ-1 AC3 and REQ-16 AC2 name no such limit. The build report also lists other wording of its own: "We sent a new link.", "If this link was for an account, a new one is on its way…", and the confirming and failed screens.
Recommendation: accept the limit and add it to the PRD, because anyone invited can join with another person's address. Then settle BUG-43's wording.

**Set aside**

5. STR-6, STR-7, STR-8 · `api/app/tasks.py:39`, called at `api/app/routers/admin_invites.py:21`, `sign_up.py:26` and `email_confirmations.py:27, 40`: a queue that fails to open would make every invite and sign-up report failure
Severity: medium
Category: core-flow
Workaround: sign in with the email and password just typed; restart the API.
Reason: under 70% likely. The STR-4 review (finding 4, never filed) says one failed opening disables the queue in that API process until a restart; I could not run Procrastinate to confirm it. If so, BUG-31 stops being rare: each sign-up is saved, answered as failed with no session, and a retry shows the expired-invite page (BUG-36). The worker still sends the emails. File it with BUG-31, whose fix covers all four callers.

6. STR-6, STR-8 · `api/app/accounts/invites.py:26-41`, `api/app/accounts/email_confirmation.py:33` and `api/app/accounts/sign_in.py:35-65`: three ways to count a limit (add to BUG-28)
Severity: low
Category: prd
Reason: invites count their own rows over any 24 hours, sign-in keeps its own limiter, and confirmations use the shared window that BUG-28 says can pass twice the limit around its end. So 10 confirmation emails can go out within moments. That limit is not in the PRD (finding 4), so harm is under 70% likely.

7. STR-6, STR-7, STR-8, STR-9, STR-40 · the same helpers written in each story
Severity: low
Category: test
Reason: no wrong behaviour.
- `runSql` is in `web/e2e/admin-invites.spec.ts:21`, `admin-log.spec.ts:13`, `confirm-email.spec.ts:23` and `join.spec.ts:25`, with a fifth copy inline in `settings.spec.ts`. `checkScreens` is in all five.
- The signed-in browser headers are built in `api/tests/accounts/test_email_settings.py:38`, `api/tests/admin/test_invites.py:40` and `api/tests/accounts/test_email_confirmation.py:62`. `add_admin` is in `test_invites.py:51` and `test_admin_log.py:32`.
- In the app, `web/lib/api/admin-log.ts`, `email-confirmations.ts`, `email-settings.ts` and `invites.ts` each repeat the client, `no-store` and REQ-12's 10 seconds.
- Three form stylesheets repeat `.narrow` and `.actions`.
The spec files are now locked, so sharing the helpers later needs a test change in each. Do it before the next batch adds a sixth copy.

8. STR-6, STR-7, STR-8 · `web/app/(account)/join/page.module.css:1`, `web/app/(public)/page.module.css:5` and `web/components/admin-header/admin-header.tsx:3`: rules 1 and 11 of `rules/nextjs.md` bent a little by each story (add to BUG-6)
Severity: low
Category: test
Reason: no wrong behaviour. STR-7 adds a third stylesheet under `app/` and imports the sign-in page's. STR-8 adds styles to the start page's. STR-6's admin header borrows the site header's stylesheet. BUG-6's note names only the import.

9. STR-8 · `web/app/(public)/page.tsx:20`: `/?email=confirmed` tells any signed-out visitor that their email is confirmed
Severity: low
Category: prd
Reason: the text is fixed and shows no data, and STR-8's matrix asks for this message when there is no session. The locked test covers only someone signed in.

10. Earlier set-asides, reread against the whole batch
Severity: medium
Category: prd
Reason: beyond findings 1 and 5, none adds up to new harm. BUG-15's wait of up to 52 minutes now applies to invite and confirmation emails, but their links last 7 days and 24 hours. BUG-16 and BUG-23 are unchanged, and they are why finding 1 would go unnoticed.

**Bug ratings**

BUG-25 to BUG-47 were filed in this batch, and none is rated below `guides/defects.md`.
- BUG-47 is spacing around centred content. I viewed its app and mockup screenshots: nothing overlaps, is cut off or breaks a lined-up edge.
- BUG-46 is the same kind of spacing defect by its text; I did not open its screenshots.
- BUG-33 and BUG-38 are extra parts, not missing ones.
The diff does not add "Re-rate every open bug.", so older bugs were not re-rated.

**Checked with no finding**

- **Order:** each of the six stories' `Tests:` commits is listed before its code.
- **Conflicts:** the valid test change settles the one clash, where joining leads. The locked test files that appear in both parts of the diff have the same blob hashes in each.
- **Data:** the batch has no Alembic revision or model change. The seed only inserts rows.
- **Accounts:**
  - Settings are read and saved only for the session's own user.
  - A link confirms only its own account, and a made-up link gets the same answer as a real one.
  - Invites and the admin log need an admin who is not suspended.
  - An invited address shows only while the invite waits, and `admin_actions` holds no name or email.
  - No token or email is in a path or query.
- **Price rule:** I recomputed the lot 1308, Technics and $104/$103 vectors from REQ-3 AC2 to AC5, and they match in both languages.
- **Leftovers:** no debug code or secrets. `ConfirmEmailNotice` and `lib/verify/` are unused until their stories, as STR-8 and STR-13 say.
- **Protected files:** no kit file, rule file, agent configuration, workflow, `release.config` or `checks/` script is in the diff.

**Not checked**

- A full test run on the final head. The last recorded is STR-9's second build: 582 passed on the merge that holds all six stories' code.
- `api/openapi.json` and the generated client, line by line.
- `docs/spec.md`, `docs/design/` and `docs/features/`, which are not in the trusted snapshot.
- Firefox and Safari.
