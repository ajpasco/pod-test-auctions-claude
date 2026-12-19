role: spec-check
story: product
provider: claude
model: claude-opus-5-5
effort: high
sandbox: read
started: 2026-12-19T16:45:34Z
finished: 2026-12-19T16:47:20Z
exit: 0
tokens: input=12 cached=345323 cache_write=130701 output=12588
turns: 35
cost_usd: 1.39
verdict: changes
commits:
tests:
screenshots:
---
This was a first-run check, as `docs/spec.md` has no `Chosen tier:` line. I read the PRD, the spec and the founder's four files in `idea/`, and opened all 14 sources. `rules/` does not exist yet, as expected. I found seven problems, none of which changes the recommendation of Medium.

**Problems**

1. **Complex, parts 1 and 3: nothing runs timed or background work**
Severity: medium
Category: prd
Cause: the tier never says what closes auctions on time (REQ-4 AC4), expires unpaid orders (REQ-8 AC4), resizes photos (REQ-2) or makes backups (REQ-16 AC7). Procrastinate, the founder's pick, disappears without a reason, and RabbitMQ is described only as carrying events. The founder's own Complex tier had three workers. The hosting list also leaves out workers and the front end.
Fix: say which services run a Procrastinate worker on their own database, and who backs up the six databases. Add the workers and front end to the hosting list.

2. **Tier table, Complex part 3 and Assumptions: wrong story count**
Severity: medium
Category: prd
Cause: the spec says 60 and 85 stories scale the founder's 46 and 70 from 13 requirements to 17. 46 × 17/13 is 60, but 70 × 17/13 is about 92.
Fix: use about 92 stories, which gives 46–184 AI hours for Option A and about 25–184 for Option B. Otherwise, give the real reason for 85.

3. **Outside services, photo and backup storage: R2 price is incomplete**
Severity: medium
Category: prd
Cause: the spec implies that an account opened before January 1, 2027 keeps $0.015 per GB. Source [9] says those accounts also move to $0.0185 on March 15, 2027.
Fix: write "$0.0185 per GB; accounts opened before January 1, 2027 pay $0.015 until March 15, 2027".

4. **Medium part 3 and Outside services: expected use is not stated**
Severity: low
Category: prd
Cause: "$0 at pilot size" and "about $15 a month" give no listing, email or backup volumes. At the PRD's limit of 8 photos of 10 MB, 125 listings fill the free 10 GB before any backup is stored.
Fix: state the assumed listings, emails a month and number of backups kept, and base the costs on them.

5. **Founder-only settings: no setting for the spare database**
Severity: low
Category: deploy
Cause: the monthly restore test uses a spare database that the founder must provide, but none of the listed settings tells the worker where it is.
Fix: name the setting. Or remove the spare database and restore into a temporary one on the same server.

6. **The stack: the list of carried-over tools is incomplete**
Severity: low
Category: prd
Cause: the spec says the founder's other tools "carry over unchanged", then lists only some. It omits these without a reason:
   - pillow-heif, for HEIC photos (REQ-2)
   - pip-audit, npm audit and Dependabot (REQ-16 AC3)
   - ESLint
   - Node.js LTS
Fix: add them, or give a reason for each one dropped.

7. **The stack, Background jobs: wrong claim about Celery**
Severity: low
Category: prd
Cause: the spec says Celery and arq each need Redis. Celery's documentation also lists RabbitMQ and Amazon SQS as stable brokers: https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/index.html (accessed 2026-12-19). The claim came from the founder's tech spec.
Fix: write "each needs a separate broker, such as Redis".

**What would you remove?**

No part or tool has to go. The spare database in item 5 is the one part that could be simplified away.

- **Medium**
  - Front end, API and PostgreSQL: the founder's stack and the tier's shape.
  - Worker and Procrastinate: REQ-2, REQ-4, REQ-7, REQ-8, REQ-10 and REQ-16.
  - Second API copy and LISTEN/NOTIFY: REQ-16 AC8 and REQ-5.
  - Stripe: REQ-8. Postmark: REQ-1 and REQ-7. R2: REQ-2 and REQ-16 AC7. Sentry: REQ-16 AC9. GitHub: REQ-10 AC7.
  - Docker Compose, for tests only: REQ-17 AC9 and AC10.
- **Complex**
  - Each of the six services names the requirements it serves.
  - The broker, gateway and monitoring belong to the tier's shape.

**Checks that passed**

- **Tiers:** leaving out Simple is allowed, because the founder's stack is two apps, and the spec says so in one sentence. Medium and Complex differ in parts. The Architecture column matches the guide word for word, and both tiers are close to the 250-word limit.
- **Recommendation:** Medium is backed by accurate quotes from the founder's tech spec and the PRD.
- **Trigger for moving up:** both conditions can be measured.
- **Hosting:** no host is offered or priced, as the founder asked. The dropped Render features are listed with replacements.
- **Other prices and versions:** Postmark, Resend, Sentry, GitHub, Next.js, FastAPI, Python and Procrastinate match their sources. Stripe's $0 is labelled an estimate with no source.

**Not checked**

- The capacity figures. The spec labels them estimates until the load test runs.
