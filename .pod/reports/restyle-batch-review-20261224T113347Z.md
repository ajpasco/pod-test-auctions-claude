role: batch-review
story: restyle
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-24T11:33:48Z
finished: 2026-12-24T11:41:31Z
exit: 0
tokens: input=48 cached=3885548 cache_write=328301 output=44023
turns: 75
cost_usd: 7.79
verdict: pass
commits:
tests:
screenshots:
---
Verdict: pass. No critical or high `fix` finding, and all 13 locked-test changes are valid. I read the whole diff, the eight stories (BUG-182, BUG-176, BUG-185, STR-58, STR-68, STR-62, STR-60, STR-66), their review and QA reports, both rule files, the PRD and the spec. I ran no tests and no git: this role is read-only.

Three findings go to the founder: the changed `checks/types`, the category migration against rollback, and the maximum in one report email. One low test gap is for the backlog, BUG-210 is confirmed as a cross-story defect, and two findings are set aside with reasons.

Checked, nothing found
- Test order (check 9): every `Tests:` commit comes before its code (fb65de1, 70ed78a, 23c3b40, 28ff028, 9619758, d6573df, 1ad245b, 95ec9dc).
- Access (check 6): no new endpoint. `support_email` is added only by `refusal` in `main.py` for `place_bid`. `listing_category_before` holds a listing ID and a category.
- Leftovers (check 7): no secrets or debug code.
- Protected files (check 12): only `checks/types` changed (finding 1). No kit, rule, agent-config, `.github/`, `release.config` or `Full tests on:` change.

Test changes
- test-change: 11f6452 valid. Thirty-three reset lines in 31 specs run the same TRUNCATE through `support/database.ts`; no assertion changed.
- test-change: 23c3b40 valid. Additions only.
- test-change: 28ff028 valid. Additions only.
- test-change: c8af41a valid. The merge keeps BUG-176's reset line and every BUG-185 check.
- test-change: b7d719a valid. Additions only, before the fix 5d5dedf.
- test-change: 9619758 valid. Additions only to `test_migrations.py` and `sell-form.spec.ts`.
- test-change: 6b250f2 valid. The test's own two fixtures made the same account; no assertion changed.
- test-change: 2c4b25f valid. Each changed line names a category or "All" that REQ-28 AC5 and AC6 replace.
- test-change: d015ba1 valid. The spec's data model has the copy table (spec.md:385).
- test-change: d6573df valid. REQ-26 AC1 changes the text, so no correct code passes the old lines. The My listings pattern also accepts 05h 40m, a minute more than the format needs; the Why names it, and it is a low test looseness.
- test-change: 5ea9cbb valid. `setFixedTime` moved only the device's clock, which BUG-87 says a countdown must ignore; every expectation is kept.
- test-change: 95ec9dc valid. REQ-27 AC1 makes the photo fill the banner, so the title can no longer start left of it.
- test-change: 5503d06 valid. The wait is an addition. Chromium computes a 1.5px border as 1px at a device ratio of 1, by my knowledge of Chromium rather than a run. The removed height check fails for the mockup's own title at line-height 1.02, by the story review's reasoning.

Findings

1. STR-58. `checks/types:15` and its header comment.
Problem: a listed check script changed. It now runs `bin/api-compat`, so it needs the network on every run, on GitHub and on a builder's computer.
Label: founder. Reason: every check-script change is a founder finding. It matches the story and spec.md:453 and 525.
Likely: 100%
Severity: low
Category: deploy

2. STR-68 with STR-58. `api/alembic/versions/0004_seven_categories.py:34-41`, `docs/deploy.md:99` and `:115`, `docs/spec.md:384` and `:390`.
Problem: revision 0004 rewrites categories in place, but the batch's deploy guide says migrations "only add to what the running release uses" and that a rollback leaves the database as it is.
- The previous release's answer models take only the ten old names. On it, opening a Design, Music or Fashion lot, listing or draft answers 500, in the deploy window and after a rollback.
- A write by the old release in that window stores an old name. The browse filter and search then miss that lot, and nothing remaps it.
- No test runs the previous release's models against the migrated data.
- `bin/api-compat` cannot see this. It would itself fail this batch on the response lists STR-68 narrows, once a `release-*` tag holding the ten names exists.
Label: founder. Reason: a migration finding below 30%. `release.deploy=no`, and spec.md:524 and 529 say nothing is deployed and no release tag may exist, so today there is no previous release to break. I could not list tags.
Recommendation: make the first release only after this batch merges. Otherwise add to `docs/deploy.md` "to roll back past this release, run `alembic downgrade app@-1` first", and add the exception lines. Have the next release's revision run the old-to-new mapping again before it stops the old names.
Likely: 20%
Severity: medium
Category: core-flow
Workaround: run `(cd api && uv run --no-dev alembic downgrade app@-1)` before starting the previous build; save a listing's category again if it was written in the window.

3. STR-62 (review finding 1, still undecided). `web/components/bid-form/bid-form.tsx:244`, `api/app/auctions/errors.py:86`, `web/e2e/report-refusal.spec.ts:177-179`, `README.md:67`.
Problem: the report email for "Your maximum is already $1,000,000, the highest allowed." repeats that message, so the draft holds the bidder's maximum.
- REQ-18 AC4 says the body gives the message shown and also leaves out the maximum; for this message both cannot hold.
- The locked test at line 179 requires the whole message in the body.
- The README sentence this batch adds says "never the maximum".
- BUG-207 shows the test's "no maximum" check can never fail, so nothing guards the rule.
Label: founder. Reason: a locked test that contradicts the PRD is the founder's decision. The harm is low: the bidder sees the draft and sends it themselves, and $1,000,000 is the public limit.
Recommendation: keep the message on screen, write "Your maximum is already the highest allowed." in the report, and change line 179 through `Test-change:` together with BUG-207.
Likely: 100% that the body holds the amount
Severity: low
Category: prd

4. BUG-185 with STR-62. `api/tests/auctions/test_report_refusal.py`, `web/e2e/report-refusal.spec.ts:261-294`, `api/app/dependencies.py:73-77`.
Problem: STR-62's tests claim every 4xx of the bid endpoint except 401 carries the address, and that panels shown instead of the form offer no report. BUG-185 added the refusal `admin_cannot_bid` and the "Admins can't bid." panel a few commits earlier, and neither test covers them. The code is right today.
Label: fix (backlog). Reason: check 5; one assertion in each file closes it, as additions with `Test-change:` and `Why:`.
Likely: 100% that the gap exists
Severity: low
Category: test

5. STR-60 with STR-66 (BUG-210, confirmed). `web/components/featured-banner/featured-banner.module.css:74` and `:90-95`, `web/lib/format.ts:36`.
Problem: STR-60 lengthens time left under a day to "03h 20m 00s". STR-66 removes the wrap from the banner's figures and sets them to 22px on one line. Together the countdown runs past the copy onto the photo from 671 to about 870 pixels wide. Either story alone fits.
Label: fix (backlog, already BUG-210). Reason: review and QA both measured it. Its rating holds: it does not show at 1280 or 390, and nothing is cut off.
Likely: 90%
Severity: medium
Category: visual

6. STR-60 review findings 1 to 3, together. `web/components/countdown/server-clock.ts:26-58`.
Problem: countdowns now run on `performance.now()`, which stops during sleep on some devices.
- After a wake, every countdown shows the sleep's length as extra time until a read of the server's time succeeds.
- If the network is not back yet, three reads fail and the next try is 5 seconds later, with no backoff.
- A slow read can replace a good one.
- The old offset was right on waking. No bug holds these three; BUG-209 covers only the fourth finding.
Label: set aside. Reason: I put the chance of a wrong time lasting more than a second at about 50%; it depends on the device and the network at waking. It corrects itself, and the server still decides when an auction ends.
Recommendation: add this to BUG-87, which stays open for its third point. On a jump, move the offset by the jump at once, then confirm with the server.
Likely: 50%
Severity: medium
Category: prd

7. STR-68, STR-60, STR-62. `web/e2e/categories.spec.ts:18`, `countdown.spec.ts:24`, `report-refusal.spec.ts:27`.
Problem: each new spec copies its own `sql()` helper again, after BUG-176 moved only the TRUNCATE into `web/e2e/support/database.ts`.
Label: set aside. Reason: these helpers run UPDATE and INSERT, which cannot deadlock the reset. It is cleanup.
Likely: 5%
Severity: low
Category: test

Open bugs (check 11): BUG-199 to BUG-211 are rated within `guides/defects.md`. BUG-199 stays medium while it has not failed CI; a second chance failure makes it deploy and high. The diff does not add "Re-rate every open bug."

For the founder at the batch stop
- Findings 1, 2 and 3.
- BUG-185's fix report asks you to confirm the wording "Admins can't bid.", which neither the PRD nor the mockup gives. BUG-200 holds the PRD and spec lines that still say an admin can bid.
- Mockup differences to choose from: BUG-209 (the lot's figure sizes), BUG-210 (the banner's figures from 671 to 870) and BUG-211 (focus on the banner's controls).
- BUG-169 stays open: STR-66's Notes name it, but its fix needs My bids and My listings, outside the story's files.
- BUG-201 and BUG-202 (gaps in `bin/api-compat`) should land before the first release tag makes the check count.
- `checks/types` now needs the network, so see a green types job on the batch pull request before merging.
