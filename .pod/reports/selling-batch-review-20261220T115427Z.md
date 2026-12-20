role: batch-review
story: selling
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-20T11:54:28Z
finished: 2026-12-20T12:03:38Z
exit: 0
tokens: input=28 cached=1554305 cache_write=248685 output=52444
turns: 41
cost_usd: 6.39
verdict: pass
commits:
tests:
screenshots:
---
Second batch review of `selling`: STR-5, STR-10, STR-11, STR-14, BUG-18, BUG-22, BUG-48, BUG-60 and BUG-72. No critical or high `fix` finding, and all 14 locked-test changes are valid, so the verdict is `pass`.

The only new code since the first batch review is BUG-72, which fixes that review's one blocker. I found nothing that reopens it. One low `fix` goes to the backlog. Six findings are for the founder: two about what BUG-72 leaves or costs, and four carried from the first batch review, which nobody has decided yet. Two are set aside.

This role is read-only, so I ran nothing. Findings come from the diff file, the trusted stories, rules and PRD, the story review and QA reports, and the worktree files the diff calls. Line numbers are lines of the new files.

**Test changes**

- **Ten commits ruled valid in the first batch review: still valid.** They are a01a423, bf1ca33, 5a5983f, f3ee8fd, f64f286, f0dbcbf, 15117d3, 3994d80, 43e3ac5 and 8d2405b. I read each again against the diff.
  - **15117d3:** the one loosened check is covered by the API test, which still refuses 7 days and 1 minute (`api/tests/listings/test_drafts.py`).
  - **43e3ac5:** the old helper's rollback expired the test's own rows, so no app code could pass it.
- **32448fe (BUG-72, on STR-5's `api/tests/accounts/test_password_reset.py`): valid.** Only two tests, three queues and a timing helper are added.
- **75129b1 (BUG-72): valid.** Only one test and its two queues are added.
- **860f4b2 (BUG-72): valid.** Only two tests, a fixture and a helper are added.
- **98986ed (BUG-72): valid.** Only one test, its fixture and two imports are added.

A search of the whole diff found no added skip, `only`, `xfail` or deselected test.

**Fix**

1. STR-10, with STR-0, STR-3, STR-5 and STR-7 · `web/app/(sell)/sell/page.module.css:1-4`: a fourth stylesheet in `web/app/`
Label: fix
Severity: low
Category: test
Problem: rule 1 of `rules/nextjs.md` allows only route files in `app/`. BUG-6 lists the stylesheets of the start, sign-in and join pages, and STR-5's two pages that import the sign-in one. This file is new in this batch, and neither BUG-6 nor any report names it.
Reason: certain, and a broken rule. `bin/rules` lets it pass (BUG-6). Add it to BUG-6 and move its four lines into a component in the same fix.

**Founder**

2. STR-5, BUG-72 · `api/app/routers/password_resets.py:27-30`, with `api/app/tasks.py:84-101`: the reset email itself may still show that an email has an account
Label: founder
Severity: critical
Category: security
Problem: only a known email within its limit makes the worker send an email, 1 to 6 seconds after the request. The fourth BUG-72 review left this open for the founder. BUG-72 is marked fixed and no follow-up is filed.
- QA has since timed those seconds: 53% (48-58), and 44% (36-52) in a fresh run. Chance is 50%.
- One measure inside the finish line, `/version` requests during the wait, gave 63% and 61% in one run, 39% and 37% in an unfinished run, and 50% and 44% in a fresh one.
- Everything was measured on one computer. No network was tested.
Reason: under 30% likely. Three runs show no steady signal, and each account allows 5 tries an hour.
Recommendation: accept for this batch. Before the first release, run the worker apart from the API and repeat QA's measures on the real host.

3. BUG-48, BUG-72, with STR-10 · `api/app/routers/password_resets.py:21-26` and `:38-61`, with `api/app/tasks.py:46-50`: what the BUG-72 fix costs
Label: founder
Severity: low
Category: core-flow
Workaround: limit requests to this address at the host's proxy. A delayed email is sent by the next sweep.
Problem:
- Before BUG-72, an unknown email cost one lookup. Now every request holds its answer for half a second, runs three commits and takes a connection from the queue's pool. Nothing limits requests by address, and the same pool queues sign-up, invite and photo jobs.
- A reset request that has to open the queue gives up 0.4 seconds after it arrived. On a host where opening takes longer, the email waits for the sweep and Sentry gets "a job was not queued". This repeats until another kind of job opens the queue.
Reason: under 30% likely to harm, and no email is lost. It is not set aside because it concerns sign-in. I read it from the code and timed no real host. The founder's acceptance of floods in BUG-72's notes was about the timing leak, not this.
Recommendation: accept for this batch. Before the first release, name a limit by address in `docs/deploy.md` and time the queue's opening on the host.

4. STR-10, STR-14 · `api/app/listings/photos.py:105-106`: the resized copies of a draft's photos are in the public bucket before publishing
Label: founder
Severity: low
Category: prd
Problem: REQ-2 AC4 says nothing is public until the seller publishes. Anyone who has a copy's address can open it without signing in. Carried from the first batch review, finding 3.
Reason: well under 30% likely. Each address holds 24 random bytes, only the draft's seller is given it, and removing a photo deletes its copies. It is another account's data, so it is not set aside.
Recommendation: accept it, and say so in the PRD's assumptions.

5. STR-5 · `api/app/accounts/password_reset.py:17-19`: a limit of 5 reset links an hour that the PRD does not have
Label: founder
Severity: low
Category: prd
Problem: past the limit the page still says a link is on its way, and nothing is sent. `README.md` describes the limit. REQ-1 AC3 names the same limit for confirmation links, but AC4 does not. Carried from the first batch review, finding 4.
Reason: under 30% likely to harm, because every link already sent works for its full hour.
Recommendation: accept it and add it to REQ-1 AC4.

6. STR-5 · `web/components/password-reset/new-password-form.tsx:45`: a saved password can look like a failure
Label: founder
Severity: low
Category: prd
Workaround: sign in with the new password.
Problem: if the answer is lost after the password is saved, the form says "That didn't go through. Try again." Trying again shows "This link has expired". Carried from the first batch review, finding 5. It is the same fault as BUG-36.
Reason: well under 30% likely.
Recommendation: accept, and fix it with BUG-36.

7. STR-5, with STR-7 from the last batch · `api/app/routers/password_resets.py:64-67` and `api/app/routers/sign_up.py:14-15`: two public endpoints that rule 19 of `rules/fastapi.md` does not list
Label: founder
Severity: low
Category: prd
Problem: rule 19 lists "asking for and completing a password reset" and "sign-up with an invite". Each story added a `/check` endpoint beside them. Both return no data and check the Origin. Carried from the first batch review, finding 6.
Reason: no wrong behaviour, so under 30% likely to harm. The remedy is a change to a rule file, which is the founder's to approve.
Recommendation: name both endpoints in rule 19.

**Set aside**

8. BUG-72, with STR-6 and STR-8 from earlier batches · `api/app/tasks.py:84-101`: BUG-72 built the fix BUG-31 asks for, for one caller only (add to BUG-31)
Severity: low
Category: prd
Reason: no new wrong behaviour, and BUG-31 is already filed. `start_or_leave` gives the usual answer and leaves a failed queueing to the sweep. The four callers BUG-31 lists still call `tasks.start` and report a saved invite or account as failed. BUG-31's fix can reuse that function.

9. STR-3, STR-5, BUG-72 · `api/app/accounts/password_reset.py:42` and `api/app/accounts/sign_in.py:48-49`: the hash of an email is written twice (add to BUG-50)
Severity: low
Category: prd
Reason: no wrong behaviour. The two keys have different prefixes and never need to match.

The first batch review's set-aside findings are all in the bug files now: BUG-50, BUG-52, BUG-54, BUG-57, BUG-64, BUG-65, BUG-70 and BUG-73. BUG-72's reviews added BUG-74 and BUG-75 and a note on BUG-31. I found none that now add up to more harm than those files say.

**Bug ratings**

BUG-52 to BUG-75 were filed in this batch, and none is rated below `guides/defects.md`. BUG-18, BUG-22, BUG-48, BUG-60 and BUG-72 carry `Status: fixed`. The diff does not add "Re-rate every open bug.", so older bugs were not re-rated.

**Checked with no finding**

- **Order:** each `Tests:` commit is listed before the code it tests, including all four BUG-72 rounds.
- **BUG-72 against the other stories:**
  - The link and notification that an unknown email borrows from the lowest account are deleted in the transaction that adds them. No path commits between the two, so that account never gets a link or an email.
  - Sign-in commits its count before it locks the user's row, so it cannot deadlock with a reset.
  - `rate_limits.count` behaves as before for confirmation links.
  - Row IDs are 64-bit, so the rows added and deleted for every request cannot use them up.
- **Conflicts:**
  - Publishing, saving a draft and adding or removing a photo all take the same lock on the listing.
  - A second Publish waits, then finds the listing published.
  - BUG-22's lock check accepts both ways STR-14 opens an auction.
- **Data:** the batch has no Alembic revision or model change.
- **Accounts:** every draft, photo and publish query filters by the seller. Another account gets the same 404 as for a missing draft.
- **Leftovers:** no debug code or secrets. Some files are outside their story's `Files:` line, and each is needed by its story: `api/app/schemas/password_resets.py`, `bin/sample-data`, `README.md`, `docs/deploy.md`, `api/openapi.json` and the generated client.
- **Protected files:** no kit file, rule file, agent configuration, workflow, `release.config`, `checks/` script or `docs/spec.md` is in the diff. `docs/prd.md` gains the founder's words and the confirmation link limit in REQ-1 AC3.

**Not checked**

- A full test run on the final head. The last full run recorded is BUG-72's fourth fix report, 754 passed; its last QA ran only the 39 reset tests.
- Not read again in this run: the browser test files, `api/tests/listings/test_photos.py` and the part of `test_password_reset.py` from before BUG-72 (beyond their test-change commits), `web/lib/api/` and the generated client. The story reviews and the first batch review covered them.
- The 39 sample photo files, and the mockup: I raised no visual finding.
- `docs/spec.md`, `docs/design/` and `docs/features/`, which are not in the trusted snapshot.
- Timing over a network, real Cloudflare R2, Firefox and Safari.
