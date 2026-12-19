role: spec-check
story: product
provider: claude
model: claude-opus-5-5
effort: high
sandbox: read
started: 2026-12-19T17:04:17Z
finished: 2026-12-19T17:08:39Z
exit: 0
tokens: input=20 cached=1249563 cache_write=239017 output=30896
turns: 88
cost_usd: 2.88
verdict: changes
commits:
tests:
screenshots:
---
This was a second-run check, for Medium with Next.js, FastAPI and PostgreSQL. I read the PRD, the founder's four files, `docs/spec.md`, both rules files and `release.config`. I found 13 problems: three high, five medium and five low. None changes the tier or the stack.

**High**

1. **Baseline for Story 0, `checks/lint` and `checks/types`: both CI jobs will fail**
Severity: high
Category: deploy
Cause: the baseline has only `checks/test` call `bin/setup`. `.github/workflows/pod.yml` runs test, lint and types as three separate jobs, each on a fresh machine that only checks out the code. The lint and types jobs would have no uv and no `node_modules`.
Fix: have all three scripts install what they need first. Lint and types can skip the database and Chromium.

2. **Production practices (Data, Deploy), Baseline and `rules/fastapi.md` rules 16 and 18: the migration steps do not work with Procrastinate**
Severity: high
Category: deploy
Cause: Procrastinate's migrations sit on their own Alembic branch [28]. That has four effects:
   - `alembic upgrade head` fails when there is more than one head. Alembic asks for `heads` or `<branch>@head` (https://alembic.sqlalchemy.org/en/latest/branches.html, accessed 2026-12-19).
   - Procrastinate's `downgrade()` raises "irreversible" (its `contrib/alembic` source on GitHub, accessed 2026-12-19). A full CI round trip therefore fails, and "every Alembic revision has a working downgrade" is untrue.
   - `alembic upgrade heads` applies `pre` and `post` migrations together, which breaks rule 18 and deploys without downtime.
   - These migrations live in the installed package, so `release.migrations=api/alembic/versions/*.py` misses them. `./release` would take no backup before a Procrastinate upgrade.

   Fix:
   - Use `heads` for a first install, and name the `pre` and `post` steps for a Procrastinate upgrade.
   - Run the round trip on the app's own branch only, and say which check script runs it.
   - State that Procrastinate's migrations are undone by restoring a backup, and tell the founder this is an exception to REQ-16 AC7.
   - Require `bin/backup` before a Procrastinate upgrade.

3. **Data model, "Work that survives a restart" and `rules/fastapi.md` rules 7 and 22: invite, confirmation and reset emails cannot be sent as designed**
Severity: high
Category: prd
Cause: `invites` and `account_tokens` store only a token's hash. Every email must come from a notification row, and its task receives only row IDs. The task therefore cannot rebuild the link. A notification row also needs a user, and an invited person has none. This blocks JRN-1 and the password reset in JRN-8.
Fix: have the send task create the token, store its hash and send the link. Let a notification row point to an invite instead of a user.

**Medium**

4. **Payments (REQ-8): late payments and late reports are not handled**
Severity: medium
Category: prd
Cause: the PRD counts a payment made before the 48-hour deadline even if Stripe reports it later, and makes Unpaid final. The spec's deadline sweep does not cover either case:
   - A Checkout session stays open for 24 hours by default (https://docs.stripe.com/api/checkout/sessions/create, accessed 2026-12-19), so a buyer could pay after the order is Unpaid.
   - Sandbox webhooks are retried only three times over a few hours [13], so an outage could lose a payment report.

   Fix: before marking an order Unpaid, have the task expire any open session and ask Stripe whether it was paid. Add the worker-to-Stripe arrow to the diagram.

5. **`rules/fastapi.md` and `rules/nextjs.md`: some rules contradict the spec or their own checks**
Severity: medium
Category: test
Cause and fix, rule by rule:
   - **FastAPI rule 2** puts every endpoint under `/api`, but the spec has `/ws`, `/healthz`, `/healthz/worker` and `/version`. Name them as exceptions.
   - **FastAPI rule 9's check** fails when `postmark` appears outside `app/notify/`. `app/settings.py` must hold `POSTMARK_API_TOKEN`. Check for calls or imports instead.
   - **FastAPI rule 17's check** fails wherever `UPDATE log_entries` appears, but the required trigger test must run that statement. Limit the check to `api/app/`.
   - **FastAPI rule 19** requires `current_user` on every endpoint that reads a user's data. Public profiles (REQ-15 AC1), sign-up and password reset have no signed-in user. Limit it to private data and name the public endpoints.
   - **Next.js rule 11** requires `kebab-case` route folders, and CI enforces it. `(public)`, `[id]`, named slots and intercepted routes all break it. Exempt Next.js's own folder syntax.
   - **Next.js rule 13** covers type sizes and radii, but neither CI nor the reviewers' list checks them. Add `font-size` and `border-radius` to the check.

6. **Code structure and `rules/nextjs.md` rule 14: no way for the browser to get its settings**
Severity: medium
Category: prd
Cause: the browser needs `API_HOST` for live updates and `SENTRY_DSN_WEB` for errors. Rule 14 bans `NEXT_PUBLIC_` names, and the spec gives no other route. The tree also omits these:
   - `instrumentation-client.ts`, where Sentry starts in the browser [39]
   - the slot folder for the lot dialog
   - the Geist font file

   Fix: say how the server passes these two values to the page, and add the missing files to the tree.

7. **Baseline (Monitoring) and source [40]: wrong claim about Sentry's defaults**
Severity: medium
Category: prd
Cause: source [40] is summarized as "personal data is left out unless asked for". That holds only before SDK 3.0, and the current release is 3.1.0 (https://pypi.org/project/sentry-sdk/, 2026-12-10). Version 3 collects request bodies, cookies and IP addresses by default (https://docs.sentry.io/platforms/python/data-management/data-collected/, accessed 2026-12-19). Request bodies here include maximum bids. The baseline says personal data is off but names no setting.
Fix: correct the source note. Name the `data_collection` settings that turn off user info, cookies and bodies, and add a test.

8. **Deploy steps and Seeds: production has no first admin**
Severity: medium
Category: prd
Cause: `app.seed` creates the first admin, but the deploy steps never run it. The spec also does not say how that admin gets a password. Only admins can invite, so nobody could join.
Fix: add the seed to the first-deploy steps, and have the admin set a password through the reset link.

**Low**

9. **Founder-only settings: three setup details are missing**
Severity: low
Category: deploy
Cause and fix:
   - `SEAL_KEY` is called "a random secret", but Fernet needs a URL-safe base64 32-byte key [41]. Give the format and a command that makes one.
   - `R2_PUBLIC_BASE_URL` needs a custom domain, because `r2.dev` addresses are rate-limited and meant for development [10]. Say so.
   - The private bucket needs CORS rules for browser uploads [38]. Add them to the founder's setup list.

10. **"Work that survives a restart": the nightly backup and monthly restore test can be skipped**
Severity: low
Category: prd
Cause: the spec says timed sweeps survive a restart in the same way as row-based work. Procrastinate does not defer a periodic task that is more than 10 minutes late [27]. A worker that is down at that time would skip the month's restore test (REQ-16 AC7), and no alert covers that.
Fix: run a frequent task that checks whether a backup or restore test is due.

11. **Founder's files: details changed or dropped without a reason**
Severity: low
Category: prd
Cause: `idea/tech-spec.md` says to save both rules files "exactly as shown". Both were rewritten, and Assumptions does not say so. In particular:
   - The founder's rule 3 allowed bid, auction and log writes only in `bidding.place` and `closing.close`. Rule 5 now allows them anywhere in `app/auctions/`.
   - The test that pins the public bid log's JSON shape is gone.
   - The descriptions of `bin/backup`, `bin/deployed-commit` and `bin/live-check` are gone, including the live check that verifies the newest closed auction.

   Fix: restore the test and the three descriptions, and explain the other changes under Assumptions.

12. **Assumptions, database driver: an open question that the docs answer**
Severity: low
Category: prd
Cause: the spec leaves Story 0 to find out whether psycopg 3 works with SQLAlchemy's async engine. SQLAlchemy documents that it does (https://docs.sqlalchemy.org/en/20/dialects/postgresql.html, accessed 2026-12-19).
Fix: cite that page and remove the asyncpg fallback.

13. **Rules with no PRD reason or dated source**
Severity: low
Category: prd
Cause: these rules cite neither:
   - FastAPI rules 3, 6, 9, 10, 11, 12, 24 and 25
   - Next.js rules 4, 11 and 20

   FastAPI 3, 6, 11, 24 and 25 and Next.js 4 and 20 follow at least partly from the founder's tech spec.
Fix: cite the founder's file or a source for each. See the removal list for the rest.

**What would you remove?**

- FastAPI rules 10 and 12, and Next.js rule 11 with its CSS Modules convention, unless each gets a reason.
- The asyncpg fallback (problem 12).
- Nothing else. Every app, store and outside service serves a named requirement.

**Checks that passed**

- **Engineering section:** it has all three parts. The Mermaid diagram shows every part of the tier and nothing extra.
- **Layout:** it follows the cited FastAPI and Next.js pages, and leaving out `internal/` is explained.
- **Stack:** the engineering section, baseline and rules describe only the chosen stack. No host is offered or priced.
- **Rules files:** both end with `## Enforced by CI`. Apart from the gap in problem 5, every rule is assigned to CI or a reviewer.
- **Baseline:** Chromium only, the README note, the `Full tests on:` behaviour, the contract check and the health checks match the guide.
- **Prices:** Postmark, Resend, R2 and Sentry match their pages today. Stripe's $0 is labelled an estimate.
- **Versions:** FastAPI, Next.js, Python, PostgreSQL, Node.js and Procrastinate match their sources.

**Not checked**

- Sources [1], [4], [14] and [15] were not reopened. The previous spec-check opened the first 14 sources and quoted the Celery page that is now [15].
- Capacity figures, which the spec labels estimates until the load test runs.
- The claim that a `next.config.ts` rewrite address is fixed at build time. The Next.js rewrites page does not say, and the spec admits this. Using `proxy.ts` is a documented alternative [34].
