role: spec-check
story: product
provider: claude
model: claude-opus-5-5
effort: high
sandbox: read
started: 2026-12-24T00:15:32Z
finished: 2026-12-24T00:19:23Z
exit: 0
tokens: input=40 cached=1965651 cache_write=152866 output=22905
turns: 32
cost_usd: 2.08
verdict: changes
commits:
tests:
screenshots:
---
I checked the phase 2 changes to the spec after the tier was picked. The spec is Medium on Next.js, FastAPI and PostgreSQL, with no host. I read the PRD, the founder's phase 2 files, `docs/spec.md`, both rules files, `release.config` and the kit's `release` script. I found 10 problems: three medium and seven low. None changes the tier, the stack or the diagram, and none needs a new part.

**Medium**

1. **Engineering, "The bell (REQ-23)" and the data model: the dot can stay on after the panel is opened**
Severity: medium
Category: prd
Cause:
   - `has_new` is "true when a row is newer than `users.notices_seen_id`". The founder's notes say "any row".
   - Confirmation and reset emails also write `notifications` rows with a user ID. Rule 22 sends `NOTIFY user_notices` for every row.
   - The bell never lists those rows. Opening the panel posts the newest listed ID, which is lower than the reset row's ID.
   - So `has_new` stays true after a password reset or a confirmation request, until a newer auction notice arrives and is opened. This breaks REQ-23 AC6.

   Fix: say that `has_new` and the cap on `POST /api/notices/seen` ("never past the user's own newest row") count only the kinds the bell lists. That is the same query in `app/notify/notices.py`.

2. **Engineering, "Compatible endpoints (REQ-31)", and `rules/fastapi.md` rule 30: an exception line has no way to name its release**
Severity: medium
Category: test
Cause:
   - A line in `api/compat-exceptions.txt` names "the one release it may ship in", and the check refuses it "for any later release".
   - Release tags are made at merge time as `release-YYYY-MM-DD-N` (`release:91-94`). When the pull request is written, the next release has no name.
   - The spec does not say how a line names its release or how `bin/api-compat` tells that it is stale. A builder has to invent this, and CI depends on it.

   Fix: a line names the baseline tag the break is measured from, and the check honours it only while that tag is the newest `release-*` tag.

3. **Engineering, "Compatible endpoints": a failed tag fetch passes the check without a word (a founder limit dropped)**
Severity: medium
Category: test
Cause:
   - The founder's notes say: "If no tag exists yet, it says so and passes; once one exists, a missing baseline fails." The spec keeps only the first half.
   - `bin/api-compat` now fetches the tags itself, so a failed `git fetch` looks the same as "no release tag yet". A breaking change would then pass REQ-31 AC3's check.

   Fix: put back the founder's second half. A fetch that fails, or a baseline tag with no `api/openapi.json`, fails the check. Only a successful fetch that returns no `release-*` tag passes.

**Low**

4. **Engineering, "Compatible endpoints": the newest tag is picked "by name", not by version order, with no reason given**
Severity: low
Category: test
Cause:
   - The founder's notes say "by version order". By plain name, `release-2027-01-05-10` sorts before `release-2027-01-05-9`.
   - `./release` picks its own baseline with `git describe --match "release-*"` (`release:63`), so the two baselines can differ.

   Fix: follow the notes. Pick by version order (`git tag --sort=-v:refname`), or say why not.

5. **Assumptions and "Verify a bid's closed auctions (REQ-25)": the `status` filter is unclear and differs from the notes with no reason**
Severity: low
Category: prd
Cause:
   - "Sent once for each status wanted" could mean two requests. Two requests cannot give one list, newest first, 24 to a page, across sold and unsold lots (REQ-25 AC1).
   - The assumption states that the notes use one comma-separated value but gives no reason for the change.

   Fix: say that it is one request with `status` repeated (`status=sold&status=unsold`) and give the reason. Otherwise keep the notes' form.

6. **Assumptions, "Both rules files now hold rules…": the spec promises CI checks that the rules files do not list**
Severity: low
Category: prd
Cause:
   - The assumption says each new rule's story "also adds its check to `bin/rules`".
   - `## Enforced by CI` lists no `bin/rules` check for FastAPI rules 4, 25 and 30 or Next.js rules 19, 21 and 23 to 25. The reviewer lists cover them, and `bin/api-compat` covers rule 30.

   Fix: remove "which also adds its check to `bin/rules`" from the assumption.

7. **`rules/fastapi.md` rule 4: it conflicts with the sample reader of REQ-19 AC3**
Severity: low
Category: prd
Cause:
   - The rule says a fingerprint is worked out only by `log.fingerprints.fingerprint`, from the body `{lot, seq, kind, data}`.
   - The sample reader under `api/tests/` hashes `{bidder, lot, seal, seq, time}`. Whichever way it is written, it breaks one half of the rule.

   Fix: reword the rule. Every fingerprint is worked out by `log.fingerprints.fingerprint(previous, body)`, and the app's log entries pass `{lot, seq, kind, data}`.

8. **`rules/fastapi.md` rule 25: "refusal" is not defined, so a reviewer cannot check "no other answer does"**
Severity: low
Category: prd
Cause:
   - The spec's assumption says `support_email` goes on every 4xx answer of the bid endpoint except 401. That includes some answers REQ-18 AC1 does not name.
   - The rule says "every refusal the bid endpoint gives a sent bid". The confirmed-email and suspension checks are shared dependencies, and other endpoints must not add the address.

   Fix: use the assumption's wording in the rule. Every 4xx answer of `POST /api/auctions/{id}/bids` except 401 carries `support_email`, and no answer from any other endpoint does.

9. **`rules/fastapi.md` rule 29 and `rules/nextjs.md` rule 22: neither CI nor the reviewer lists cover them**
Severity: low
Category: prd
Cause: the reviewer lists cover FastAPI rules "22 to 28" and Next.js rules "20, 21 and 23 to 25". Neither `## Enforced by CI` section names these two rules, so nobody is told to check them.
Fix: add FastAPI 29 and Next.js 22 to their files' reviewer lists.

10. **Assumptions and Production practices, REQ-32: the "release tests" have no home**
Severity: low
Category: test
Cause:
   - The spec says "The release tests of REQ-32 prove it", but neither Tests nor the phase 2 table says where they live or which script runs them.
   - `./release` is a kit file, which a project story cannot change.

   Fix: name the place, for example a scratch-repository test under `tests/` that runs `git diff --quiet <base> <head> -- ':(top,glob)**/*'` on the four cases. Or remove the sentence.

**What would you remove?**

Nothing. Each phase 2 addition serves a named requirement:
- `bin/log-inventory` serves REQ-19 AC6, and `bin/verify-all` serves REQ-16 AC11.
- `bin/api-compat` and `api/compat-exceptions.txt` serve REQ-31.
- `listing_category_before` serves REQ-16 AC7 and REQ-28 AC6, and `users.notices_seen_id` serves REQ-23 AC6.
- `report-refusal/` serves REQ-18, the "/" listener serves REQ-29 AC6, and `REPEATABLE READ` serves REQ-20 AC5 [66].

Phase 2 adds no service, queue or dependency, and no price.

**Checks that passed**

- **Engineering section:** it has all three parts. The diagram shows every part of the tier and nothing else, including the new-notice messages, the `increment` field and the worker's notice rows. The layout still follows [16] and [30].
- **Stack:** no section describes a stack the founder did not choose. REQ-30 and REQ-33 are left out, as D-12 and D-15 decide.
- **Departures from the founder's notes:** these have reasons:
  - `**/*` instead of `**`. I confirmed in gitglossary 2.98.0 (2026-12-21) that other consecutive asterisks are "invalid". I also confirmed that `release:65` applies the value with `:(top,glob)`.
  - The script fetches the tags itself, and the rules files are changed by additions only.
  - The 80-character banner test, and the 1-minute test target for non-bidder notices.
  - The D-21 list matches the founder's seven items.
- **Sources opened:**
  - [62] says what the spec claims.
  - [63] gives `fetch-depth` 1 and `fetch-tags` false, and the kit's workflow sets `persist-credentials: false`, so the "public repository, no token" assumption holds.
  - [66] says a repeatable-read snapshot starts at the first statement and a read-only transaction has no serialization conflicts.
- **Baseline:** "Added in phase 2" fits a full-stack app and the guide. The `Full tests on:` line, Chromium only, and the contract and health checks are unchanged.
- **Rules:** both files end with `## Enforced by CI`. Apart from problem 9, every rule is named for CI or a reviewer.

**Not checked**

- Sources [61], [64] and [65] were not reopened. Their claims match what I know of git-fetch, WCAG 2.1.4 and RFC 6068.
- Sources [1] to [60] were checked by earlier spec-checks and were not reopened.
- I did not run the founder's sample through the new formula. This role cannot run commands.
