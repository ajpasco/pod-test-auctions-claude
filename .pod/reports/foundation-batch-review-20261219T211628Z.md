role: batch-review
story: foundation
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-19T21:16:28Z
finished: 2026-12-19T21:25:28Z
exit: 0
tokens: input=32 cached=2474900 cache_write=353943 output=50901
turns: 61
cost_usd: 8.19
verdict: pass
commits:
tests:
screenshots:
---
Batch review of `foundation`: STR-0, STR-1, STR-2, STR-3, STR-4 and STR-12. There is no critical or high `fix` finding, and all three locked-test changes are valid. One new medium `fix` goes to the backlog: the batch's alerts each reach the team only once. Five findings are for the founder, and seven are set aside.

This role is read-only, so I ran nothing. Findings come from the diff file, the trusted stories, rules, PRD and mockup, and the 14 review and QA reports. Line numbers are lines of the new files. `docs/spec.md` is not in the trusted snapshot, so I checked nothing against it.

**Test changes**

- **a6b9763 (STR-0): valid.** `--directory api` with `--project api` points uv at `api/api`, so only a misplaced second project could pass the old seed command. The stand-in's `{}` reply to an upload is one the S3 client treats as failed; this rests on the STR-0 review's reading of the installed botocore. No assertion is removed, and `test_backup_fails_when_storage_refuses` still guards refused uploads.
- **ad8c0a0 (STR-0): valid.** It only adds one test for two server commands, with no skip, early return or deselection.
- **dde15c3 (STR-2): valid.**
  - `format.test.ts` and `screen-check.ts`: `bin/rules.py:60-63` refuses `Intl.DateTimeFormat` and `toFixed(` outside `lib/format.ts`, as rule 12 of `rules/nextjs.md` says, so no app code could pass the old files. The new time test expects exact text in a fixed zone, and the 4.5:1 limit is unchanged.
  - `frame.spec.ts`: the mockup's phone menu (`v-menu`, `b-menu`) is a panel under the header, and `site-menu.module.css:2-16` makes it 260 pixels wide at the right, so it covers the heading's middle at 390. Clicking the heading's left end still proves that a click outside closes the menu.

**Fix**

1. STR-0, STR-1, STR-4 · `docs/deploy.md:62`, with `api/app/ops/health.py:68`, `api/app/notify/due.py:48` and `api/app/worker.py:36, 57`: each alert reaches the team once, ever
Label: fix
Severity: medium
Category: prd
Problem: the runbook's only Sentry rule emails the team "when a new issue is created". Every alert this batch raises has fixed wording: worker not seen, email outcome unknown, heartbeat failed, loop step failed. Sentry groups repeats into the first issue, so the second worker stop or the second lost email emails nobody, resolved or not. REQ-16 AC9 asks for alerts within 5 minutes.
Reason: over 70% likely, because that trigger fires only for a first-seen issue. The STR-4 review set this aside for one alert, but across the batch it is every alert. It is medium because nothing is deployed and the runbook's uptime checker (line 64) still covers a stopped worker.
Fix: add a second trigger to the runbook's rule, for an issue that returns after being resolved or is seen again after an hour. Or give each outage or row its own fingerprint.

**Founder**

2. STR-0 · `checks/env.sh`, `checks/lint`, `checks/skip-slow`, `checks/test`, `checks/types`: check scripts changed
Label: founder
Severity: low
Category: test
Problem: none found.
- `env.sh` holds only made-up settings and always replaces `DATABASE_URL`.
- `test` runs the migration round trip, pytest and Node's tests before `skip-slow` can end it, and `skip-slow` skips only Playwright, only on GitHub.
- `types` also checks `local`, which is stricter than the rule.
- All three call `bin/setup --tools`. On a runner without uv or Node 26, `bin/tools.sh:18, 40` downloads uv's installer (version pinned, no checksum) and the newest Node 26 (checksum from the same site).
Recommendation: accept.

3. STR-0 · `.github/dependabot.yml:1`: new file under `.github/`
Label: founder
Severity: low
Category: prd
Problem: none found. It asks for weekly updates for `uv` in `api/` and `npm` in `web/`, as the story says.
Recommendation: accept.

4. STR-3 · `web/components/sign-in-form/sign-in-form.tsx:33`: a stale sign-in tab reports success without checking the password
Label: founder
Severity: low
Category: prd
Problem: with one person signed in, a sign-in tab opened earlier gets `wrong_csrf_token` from the API, and the form treats that as success. QA confirmed it: Theo's email with a wrong password opened the browse page as Priya, with no message. A locked test now fixes the behaviour (`web/e2e/sign-in.spec.ts:132`).
Reason: under 30% likely to harm. It needs a shared browser and a tab left open, and the first account was already open there. It concerns sign-in, so it is not set aside.
Recommendation: accept, or have the form say who is already signed in.

5. STR-3 · `api/app/accounts/sign_in.py:60-64`: records of wrong passwords are never deleted
Label: founder
Severity: low
Category: prd
Problem: each email tried leaves up to five rows keyed by a plain SHA-256 of the address. They would outlast a deleted account, whose email REQ-15 AC2 says is erased.
Reason: under 30% likely to harm, because it needs database access.
Recommendation: accept now. Have the accounts sweep delete `sign-in:` rows over 30 minutes old in a later story.

6. STR-1 · `api/app/dependencies.py:72-77`: a suspended admin is refused on every admin endpoint
Label: founder
Severity: low
Category: prd
Problem: REQ-11 AC6 names only bidding, selling, rating and inviting. The code is stricter, and a locked test fixes it.
Recommendation: accept. Otherwise a suspended admin could restore their own account.

**Set aside**

7. STR-1, STR-3 · `api/app/accounts/rate_limits.py:12` and `api/app/accounts/sign_in.py:35-65`: two rate limiters on one table
Severity: low
Category: prd
Reason: STR-3's own comment says the shared counter lets a full limit pass around a window's end, and it wrote a second limiter. The shared one will serve REQ-16 AC2, so 40 bids could pass within seconds. It is under 70% likely that the PRD means a sliding minute, and no endpoint uses it yet. Decide before STR-6 and STR-24.

8. STR-12 · `api/app/log/entries.py:19-22`: the lock check can also refuse a caller that holds the lock (add to BUG-22)
Severity: low
Category: core-flow
Workaround: do not write the auction's row inside a savepoint before adding the entry.
Reason: if a caller locks the row and then updates it inside a savepoint, the new row version carries the savepoint's number, and `add` raises `LockNotHeld`. A valid bid would get a 500. The docstring warns only about locking inside a savepoint. Nothing calls `add` yet, so harm is under 70% likely. Settle it with BUG-22 before STR-14 and STR-24.

9. STR-0, STR-2, STR-3 · `web/e2e/start-page.spec.ts:38`: the locked test "each account sees only its own name" now passes on hidden text
Severity: low
Category: test
Reason: the page shows initials, as the mockup's `b-menu` draws. The test finds the full name only in the one-pixel text for screen readers (`web/components/site-menu/site-menu.tsx:56`). It still proves that the other account's name is absent, so nothing is exposed.

10. STR-0, STR-3 · `api/local/session.py:30-36`: a second copy of starting a session
Severity: low
Category: test
Reason: it repeats `app/accounts/sessions.py:37` with its own 30 days and an exact-case email match. It is local only and refused in production, but a later change to sessions must touch both.

11. STR-3 · `web/components/sign-in-form/sign-in-form.tsx:23`: the front end holds the 15-minute pause
Severity: low
Category: prd
Reason: it bends rule 6 of `rules/nextjs.md` a little. The API still decides, so a changed number would only re-enable the button at the wrong time.

12. STR-0, STR-4 · `api/app/worker.py:36`, with BUG-17 and BUG-19: three sources can use up the Sentry allowance
Severity: low
Category: prd
Reason: a failed heartbeat reports every 10 seconds, beside the two filed bugs. No real email kind exists yet, so only a long database outage could do it today. Fix the heartbeat with BUG-17 and BUG-19, reporting once per outage as `keep_time` already does.

13. Earlier set-asides, reread against the whole batch
Severity: medium
Category: prd
Reason: none adds up to harm beyond findings 1 and 12. Two still need a decision before their features. The countdown follows the device's clock (STR-2 review, finding 2, medium), which matters before STR-15. A failed opening of the queue disables it until a restart (STR-4 review, finding 4, medium), which matters before STR-5.

**Bug ratings**

BUG-6 to BUG-22 were filed in this batch, and none is rated below `guides/defects.md`. The diff does not add "Re-rate every open bug.", so older bugs were not checked. Two are worth watching:
- **BUG-8:** fix it before the first deploy. On a host that cannot reach the package index at start, it becomes a broken deploy and high.
- **BUG-21:** it becomes high once a built screen shows the overlap. Today only the test-only parts page does.

**Checked with no finding**

- **Order:** each story's `Tests:` commit is listed before its code.
- **Data:** both revisions are new and none is edited after merge. The downgrade of `0002` drops everything its upgrade makes, in dependency order.
- **Accounts:** only `/api/me`, `/api/session`, sign-in and sign-out work, and each reads or ends only the caller's own session. The header's session call is cached for one request and never stored. Every stub keeps its access and CSRF checks.
- **Leftovers:** no debug code or secrets. The one `TODO` is in the generated client.
- **Protected files:** no kit file, rule file, agent configuration, workflow or `release.config` changed.

**Not checked**

- No report shows `checks/test` run on the batch head: STR-3's QA and STR-12's second QA both skipped the full regression. Batch QA should run it next.
- Which files each commit holds, because the diff combines them. The test lock covers this.
- `api/openapi.json`, the generated client and both lock files, line by line.
- Firefox and Safari.
