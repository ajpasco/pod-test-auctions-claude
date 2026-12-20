role: batch-review
story: selling
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-20T05:34:25Z
finished: 2026-12-20T05:46:58Z
exit: 0
tokens: input=56 cached=5026178 cache_write=351337 output=71440
turns: 78
cost_usd: 9.48
verdict: changes
commits:
tests:
screenshots:
---
Batch review of `selling`: STR-5, STR-10, STR-11, STR-14, BUG-18, BUG-22, BUG-48 and BUG-60. One critical `fix` finding blocks: the password reset answer shows by its timing whether an email has an account. All ten locked-test changes are valid. One low `fix` goes to the backlog, four findings are for the founder, and five are set aside.

This role is read-only, so I ran nothing. Findings come from the diff file, the trusted stories, rules, PRD and mockup, the story review and QA reports, and the worktree files the diff calls. Line numbers are lines of the new files.

**Test changes**

- **a01a423 (BUG-48, on STR-1's `api/tests/test_timed_work.py`): valid.** Only one test and its imports are added.
- **bf1ca33 (BUG-18, on STR-2's `web/e2e/frame.spec.ts`): valid.** Only one test, its import and a test-only feature that admins alone see are added.
- **5a5983f (STR-5, on its own tests): valid.** Only one row reload and one clean-up are added.
- **f3ee8fd (BUG-22, on STR-12's `api/tests/log/test_chain.py`): valid.** Only one 12-case test is added.
- **f64f286 (STR-11): valid.** Only three tests are added.
- **f0dbcbf (STR-11): valid.** Only the helper changes, to use the offset of the day typed. The times typed and the results expected are the same.
- **15117d3 (BUG-60, on STR-11's `web/e2e/sell-form.spec.ts`): valid.** The one loosened check is named: a limit 2 to 62 minutes too long. The API test still refuses 7 days and 1 minute. A form that passes the old test in the repeated hour would refuse a start exactly 7 days away.
- **3994d80 (STR-14, on STR-11's test): valid.** The check that Publish is absent became a check that it shows. Only a preview with no Publish passes the old one.
- **43e3ac5 (STR-14, on its own helper): valid.** The rollback expired the test's own rows, so the old helper failed whatever the app did.
- **8d2405b (STR-14, on STR-9's `web/e2e/admin-log.spec.ts`): valid.** Only the setup changes, to name lot 1277. The old setup passes only with no sample lots.

None of the additions skips, returns early or deselects a test.

**Fix**

1. STR-3, STR-5, BUG-48 · `api/app/accounts/password_reset.py:21-39`, with `api/app/routers/password_resets.py:22-24` and `api/app/tasks.py:40-45`: asking for a reset link shows whether an email has an account
Label: fix
Severity: critical
Category: security
Problem: STR-3 and STR-5 conflict.
- STR-3's matrix asks for "the same message for both, with similar timing" at sign-in. The code spends a password check on an unknown email, and `api/tests/accounts/test_sign_in.py:144` times it.
- STR-5 gives the same message but not the same work. An unknown email costs one lookup. A known one also counts the request, saves a link and a notification, and queues a job.
- STR-5's QA measured medians of 8.1 ms for a known email and 4.9 ms for an unknown one. Past the 5-link limit they were 4.2 and 3.2 ms. Unknown emails have no limit, so anyone can repeat the timing.
- If queueing fails after the save, only a known email gets an error. With BUG-48's change, a queue that cannot open waits up to 30 seconds and then fails, again only for a known email. BUG-31 lists four callers and not this one.
Reason: over 30% likely, and it concerns sign-in. The STR-5 review labelled it `founder` at under 30% before anyone had measured it. QA's figures came after that review. They were taken on one computer, not over a network, but a difference of about 3 ms shows up after a few dozen tries. REQ-1 AC4 hides whether an email has an account, and this gets round it for people with no invite.
Fix: hold every answer from this endpoint to one minimum time, counted from the start of the request. After the commit, catch a failed `tasks.start` and give the usual answer, leaving the email to the sweep. Add a timing test like STR-3's, and add `password_resets.py:24` to BUG-31.

2. BUG-18, BUG-22, BUG-48, BUG-60 · `stories/BUG-18.md`, `BUG-22.md`, `BUG-48.md` and `BUG-60.md`: fixed in this batch but not marked
Label: fix
Severity: low
Category: prd
Problem: each fix has merged into the batch, but none of the files has the `Status: fixed` line that `guides/defects.md` asks for. BUG-60 is rated high, so it still counts as an open high bug.
Reason: certain. BUG-3's `v-reset-expired` part is also settled by STR-5 and could be noted there.

**Founder**

3. STR-10, STR-14 · `api/app/listings/photos.py:105-106`: the resized copies of a draft's photos are in the public bucket before publishing
Label: founder
Severity: low
Category: prd
Problem: REQ-2 AC4 says nothing is public until the seller publishes. Anyone who has a copy's address can open it without signing in. Both STR-10 reviews raised this and said that changing it would change STR-14. STR-14 is now built the same way, so the decision is still open.
Reason: harm is well under 30% likely. Each address holds 24 random bytes, the API gives it only to the draft's seller, and removing a photo deletes its copies. It is another account's data, so it is not set aside.
Recommendation: accept it, and say so in the PRD's assumptions.

4. STR-5 · `api/app/accounts/password_reset.py:16-18`: a limit of 5 reset links an hour that the PRD does not have
Label: founder
Severity: low
Category: prd
Problem: past the limit the page still says a link is on its way, and nothing is sent. `README.md` already describes the limit. The founder kept the same limit for confirmation links, and REQ-1 AC3 now names it. AC4 does not.
Reason: under 30% likely to harm, because every link already sent works for its full hour.
Recommendation: accept it and add it to REQ-1 AC4.

5. STR-5 · `web/components/password-reset/new-password-form.tsx:45`: a saved password can look like a failure
Label: founder
Severity: low
Category: prd
Workaround: sign in with the new password.
Problem: if the answer is lost after the password is saved, the form says "That didn't go through. Try again." Trying again shows "This link has expired". It is carried from the STR-5 review and is the same fault as BUG-36.
Reason: well under 30% likely.
Recommendation: accept, and fix it with BUG-36.

6. STR-5, with STR-7 from the last batch · `api/app/routers/password_resets.py:30-33` and `api/app/routers/sign_up.py:14-15`: two public endpoints that rule 19 of `rules/fastapi.md` does not list
Label: founder
Severity: low
Category: prd
Problem: rule 19 lists "asking for and completing a password reset" and "sign-up with an invite". Each story added a `/check` endpoint beside them, and each review counted it as part of the listed one. Both return no data and check the Origin.
Reason: no wrong behaviour, so harm is under 30% likely. The remedy is a change to a rule file, which is the founder's to approve.
Recommendation: name both endpoints in rule 19.

**Set aside**

7. STR-5, STR-10, STR-14 · `api/app/listings/photos.py:162-190` and `:235`, with `api/app/tasks.py:73-76` and `api/app/worker.py:40-58`: a photo that cannot be checked is tried every minute for good, in the process that now opens auctions and sends reset emails (BUG-52, BUG-54, BUG-57)
Severity: medium
Category: core-flow
Workaround: remove the photo; give the worker at least 2 GB of memory.
Reason: under 70% likely, and each part is already filed. Together they matter more than apart.
- The check task has no limit on tries, and the sweep starts it again each minute until the seller removes the photo.
- With BUG-54's very large photo, each try can end the worker. STR-14's opening loop and STR-5's emails stop with it until it restarts. Reset links last 1 hour.
- With BUG-57, one hung check holds up every email, because the worker runs one task at a time.
Fix BUG-52 and BUG-54 before the first release, and stop retrying a photo after a set number of failures.

8. STR-5, STR-10, STR-11, STR-14 · the same helpers written again in each story (add to BUG-50)
Severity: low
Category: test
Reason: no wrong behaviour.
- `runSql` or `sql`, and `checkScreens`, are new in `web/e2e/password-reset.spec.ts`, `publish.spec.ts`, `sell-form.spec.ts` and `sell-photos.spec.ts`. That makes nine copies of each.
- The `Seller` class is in both `api/tests/listings/test_drafts.py:46` and `test_photos.py`. The `sessions` fixture is in `test_opening.py` and `test_photos.py`.
- "Use JPEG, PNG or HEIC files up to 10 MB." is written in `api/app/schemas/listing_photos.py:7`, `api/app/listings/rules.py` and `web/components/photo-picker/photo-picker.tsx`.

9. STR-11, STR-14 · `api/app/listings/rules.py:49`, with `api/app/auctions/clock.py:17`: the database clock is read in two ways (BUG-64)
Severity: low
Category: prd
Reason: no wrong behaviour today. The start check reads the clock itself, to the microsecond. Opening uses `db_now`, to the millisecond, and the sample clock reaches only `db_now`. `clock.py` now exists, so BUG-64 can be done.

10. STR-10, STR-11, STR-14 · `api/tests/listings/test_drafts.py:288`: REQ-2 AC4 is claimed, but two of its checks cannot fail yet (BUG-65, BUG-70)
Severity: low
Category: test
Reason: the code is right by reading. The search check asks an endpoint that still answers 501, and no test removes a photo while its listing is published. STR-15, STR-16 and STR-19 each have a matrix row for drafts.

11. STR-10, STR-14 · `api/app/seed/listings.py:191` and `:244-249`, with `api/app/storage.py:26-28`: the sample data stores 39 photo files on every load, each through a new storage client
Severity: low
Category: test
Reason: no wrong behaviour, and I did not time it. Thirteen browser test files load the sample data, several before each test, so the test run gets slower with each story.

**Bug ratings**

BUG-52 to BUG-71 were filed in this batch, and none is rated below `guides/defects.md`.
- **BUG-53:** not data loss. The seller is told, and still has the file.
- **BUG-54:** medium stands, because it has a workaround. Its harm is now to a core flow (finding 7).
- **BUG-71:** I viewed QA's app and mockup screenshots. The tag sits under the heading in the same dialog, and nothing overlaps or is cut off. **See my listings** is missing because STR-21 adds it.

The diff does not add "Re-rate every open bug.", so older bugs were not re-rated.

**Checked with no finding**

- **Order:** each story's and bug's `Tests:` commit is listed before its code.
- **Conflicts:**
  - Sign-in, a reset and starting a draft each lock the user's row once, and I found no deadlock between them.
  - Publishing locks the listing, so a save, a new photo or a removal waits and then finds it published.
  - BUG-22's lock check accepts both ways STR-14 opens an auction.
- **Data:** the batch has no Alembic revision or model change. The seed only inserts rows, and its clock refuses to run outside local mode.
- **Accounts:** every draft, photo and publish query filters by the seller, and another account gets the same 404 as for a missing draft. A reset touches only the link's own account.
- **Stories and PRD:** the 46 story files change only their `Files:` and `Needs` lines, as the founder asked. The PRD gains the founder's words and the limit in REQ-1 AC3.
- **Leftovers:** no debug code, secrets or skipped tests. `bin/sample-data` now starts the storage stand-in when `bin/dev` is not running, and the STR-14 build report names it.
- **Protected files:** no kit file, rule file, agent configuration, workflow, `release.config`, `checks/` script or `docs/spec.md` is in the diff.

**Not checked**

- A full test run on the final head. The last recorded is the STR-14 build: 746 passed.
- The 39 sample photo files, `api/openapi.json` and the generated client, line by line.
- `docs/spec.md`, `docs/design/` and `docs/features/`, which are not in the trusted snapshot.
- Real Cloudflare R2, Firefox and Safari.
