role: batch-review
story: final-check
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-31T23:19:38Z
finished: 2026-12-31T23:31:36Z
exit: 0
tokens: input=108 cached=9623343 cache_write=598788 output=59730
turns: 117
cost_usd: 14.37
verdict: changes
commits:
tests:
screenshots:
---
Conflicts: none

## Summary

Batch `final-check`: stories STR-81 to STR-88, pull requests #184 to #191, new bugs BUG-386 to BUG-409.

One finding is `now`, so the verdict is `changes`: the known chance failure in `web/e2e/live.spec.ts` (BUG-136) has now failed a GitHub test job twice, and this batch makes it more likely. Two more findings are `release`. No locked-test change is invalid.

What I read:
- The whole diff file, except the bytes of its PNG pictures.
- The trusted stories, both rule files, and the PRD, spec and mockup where a finding needed them.
- The latest review of STR-81, STR-87 and STR-88 and the QA of STR-88 in full, and the finding lines of every other STR-8x review and QA report of 2026-12-31.

This role is read-only, so I ran nothing. Every proof below is "read" or "guess".

## Findings

### 1. The live-page test that fails on a timestamp has failed GitHub CI twice by chance, and this batch gives every message a second timestamp (BUG-136)

Stories: STR-82 (adds `starts_at` to every live message and edits this test's key list), STR-85 (pull request #185, where it failed), BUG-136.

File: `web/e2e/live.spec.ts:125`, in the test at `:100`. The messages are built in `api/app/live/state.py` and `api/app/schemas/live.py`.

Problem:
- Line 125 is `expect(message).not.toContain('131000')`, run on the raw text of every live message the browse page hears. It means to show that Priya's $131,000 maximum is not sent.
- It also matches any timestamp that falls on millisecond 131, such as `"ends_at":"2027-01-04T16:34:35.131000Z"`.
- It failed the GitHub test job on #177 (run 52319804967) and again on #185 in this batch (run 52942727269). BUG-136 itself now says "That is its second chance failure of a GitHub test job".
- STR-82 makes it more likely. Each message now also carries `starts_at`, so each has two timestamps where it had one. The same commit pair (088213a, 9f84e9c) edited lines 122-124 of this test and left line 125 as it was.
- No story owns the fix. STR-85's reviews call it "the known BUG-136" and move on. The bug file has no `When:` line and sits on the backlog.

Fix: check the value the test means to exclude, not the raw text. For example, replace line 125 with `expect(Object.values(JSON.parse(message))).not.toContain(13_100_000)`. Lines 122-124 already prove no other field is sent. This is a locked test, so the change needs the test-change process in AGENTS.md.

Breaks: `guides/defects.md`, "a CI check fails, including a test that will fail on a fixed date or has failed CI by chance more than once". The harm is a GitHub test job that fails with nothing wrong, on any pull request, the batch merge or the release.
Chance: occasional. One heard message's `ends_at` or `starts_at` must fall on millisecond 131. It has happened in two GitHub runs, once in STR-85's local build and once in BUG-133's fix run.
Proof: read. `.pod/reports/STR-85-ci-20261231T111848Z.md` and BUG-136's two "Seen again" lines record the failures; `live.spec.ts:121-126` and the diff's `starts_at` show the cause. I did not run it.
Flow: works. No user task is involved; the cost is a failed CI job and a rerun.
Live with it: skipped, as a finding not about users (`guides/findings.md`).
When: now
Severity: medium. Test-only defects are at most medium, and `severity.deploy=low-critical` in `pod.config` allows it.
Category: deploy

### 2. The search proof asks for scheduled load-test lots, and the new load seed makes none

Stories: STR-88 (BUG-107) against STR-55's search proof.

File: `proof/load/_load.py:244` (and the comment at `:226`), `proof/load/search.py:51-63`, `api/app/seed/load_test.py:108-117`.

Problem:
- Before STR-88 the seed made one lot in ten scheduled. The removed SQL had `WHEN 0 THEN 'scheduled' WHEN 1 THEN 'unsold' ELSE 'live'`.
- The new seed opens every auction at once: "One in ten closed unsold over a week ago, and the rest live". No seeded lot is scheduled.
- `_load.py:244` still sends `query("some", search="watch", show="scheduled")`, and `search.py:51-63` fails the proof when a "some" search finds nothing. The proof's stack holds only the load-test listings.
- STR-88's Out of scope and BUG-107 both say the search and pages proofs are rerun after this merge. That rerun will show a failed check, "searches that should find lots and found none".
- STR-88's review noted the stale comment at `:226` and the empty scheduled view, but not that line 244 requires a result.

Fix: either change line 244 to `query("any", search="watch", show="scheduled")` and correct the comment at `:226`, or have the seed keep one lot in ten scheduled by giving it a future start before `scheduling.schedule`. Then rerun the search and pages proofs.

Breaks: PRD REQ-17, "Each test's script and results are published, failures included. None may fail at launch.", and its AC8, "Search at scale: across 100,000 seeded listings, 95% of searches answer within 1 second."
Chance: normal. The orchestrator reruns the search proof on the new seed, as BUG-107 and STR-88 say, and nothing else has to go wrong.
Proof: read. The three files above, and the diff of `load_test.py`. I did not run the proof.
Flow: works. No user task is involved; the search itself is unchanged.
Live with it: no (PRD). The published search result would carry a failed check, which REQ-17 does not allow at launch.
When: release
Severity: medium
Category: test

### 3. The published close-load result predates the bidder pages' new reads, and the proof does not judge them

Stories: STR-81 (a page with a bid form reads the lot again on each live change), with STR-65's bid-history reload from an earlier batch.

File: `web/components/bid-panel/current-lot.ts:39-44`, `load/close.js`, `proof/load/close.py`, `web/components/bid-log/bid-history.tsx:40-52`.

Problem:
- Since STR-81, every signed-in page with a bid form sends `GET /api/lots/{n}` when the live price or bid count changes. Live messages come up to every 200 ms for a lot (`docs/spec.md:484`), so at a busy close each such page can send several reads a second.
- `docs/spec.md:483` avoided this kind of fetch: "At 50 bids a second, that fetch would be hundreds of extra calls a second."
- The founder chose the narrow option on 2026-12-31 and asked for the load run before the release. `load/close.js` now makes the reads, tagged "lot read".
- Three things are still open, and no bug or story tracks them:
  - The close proof has not been run since.
  - `proof/load/close.py` has no check of the "lot read" answers, so slow or failed reads would not fail it.
  - `close.js` does not copy the bid history's reload on each bid, which every lot page makes, visitors' too.

Fix: add a check of the "lot read" answers to `close.py` (status 200 and a time limit), decide with the founder whether the watchers also make the bid-history read, then run and publish the close proof before the release.

Breaks: PRD REQ-16 AC5, "With 1,000 people watching one auction and 50 bids a second at its close, no bid is lost and updates still arrive within 1 second.", if the run misses it.
Chance: unknown. It needs a busy close with many signed-in bidders on the lot; without a run I can't tell whether two API copies keep to 1 second.
Proof: guess. The read path, the missing check in `close.py` and "The full load proof (proof/load/close.py) has not been run with the new reads" (`.pod/reports/STR-81-review-20261231T175145Z.md`) are read. That the app would miss the target is a guess.
Flow: works. Bidding and the live form work in the tests; the cost is the API's load at a busy close.
Live with it: no (PRD). If the run misses, bids and updates slow for everyone at the busiest moment; until it is run nobody knows.
When: release
Severity: medium
Category: prd

## Notes

- Bugs fixed by the merged STR-87 (#191: BUG-195, BUG-196, BUG-202, BUG-387, BUG-406) and STR-88 (#190: BUG-107, BUG-129, BUG-382, BUG-388) have no `Status: fixed` line yet; BUG-406 still reads `When: release`.
- Every `Status: fixed` the diff adds has a merged pull request in this batch (#184 to #189). No bug file loses its `When:`, moves to `later` or gains `Founder's words:`, and every new bug file has a `When:`.
- BUG-136 has no `When:` line; it never had one, so check 13 does not apply, and finding 1 gives it one.
- Test changes: the 28 ruled valid hold up against the diff. The two ruled invalid (57a1b54, 30b416b) were put back exactly by a0a3aef and 0c99537.
- Every story's `Tests:` commit comes before its code. STR-87 has three, one for each round, each before that round's code.
- Check 12: nothing changed under `checks/`, `.github/`, the rule files, the kit, agent configuration, `release.config` or `docs/spec.md`. `bin/api-compat` and `bin/live-check` are named by STR-87 and are not `checks/` scripts.
- Check 11: no bug filed in this batch is rated below `guides/defects.md`.
- Check 6: `order_status` and `order_id` reach only the buyer, `returnTo` follows only `/settings` and `/orders/<id>`, and the log's user map is keyed by the UUID `web/proxy.ts:11` sets on every request.
- Migration `0009_rate_limit_times.py` is the only data change and has a working downgrade. During a rolling deploy an old API copy resets a window without clearing `later_offsets`, so one window could be over-counted; it errs towards refusing sooner.
- `rules/fastapi.md` rule 30: STR-83 narrows the accepted `location` values with no line in `api/compat-exceptions.txt`. No `release-*` tag exists, so nothing is compared and no older front end is live. From my earlier reading of `bin/api-compat`, it does not compare a string's `pattern`, so a later narrowing of this kind would pass unseen.
- The email mask pattern is kept twice (`api/app/observability.py:33`, `web/lib/log.ts:9`); BUG-407 and BUG-409 should change both together.
- The load seed now takes about 5 minutes and runs twice in the API test suite (`test_load_seed_writers.py`, `test_search.py`), about 11 minutes more per run (STR-88 review and QA).
- BUG-402 is confirmed: the put-back checks for "holding the price down" can no longer fail.
- `api/app/auctions/extension.py:58` has a stale comment.
- New browser tests repeat the same helpers in many files (`apiBid`, `bid` and `rivalBid`; `openLot`; `formReady`; `sql` and `python`), and `live-terms.spec.ts` has `openBikeAt995` beside `openBikeAtPrice`. Test style only.
- The two log speed tests judge real time against a 1-second limit; the builds measured milliseconds, so the margin is wide.
- `accounts/ratings.py` locks the order's row before it checks who is asking; the answer is the same either way.
- A person already signed in who opens `/sign-in?next=…` goes to the browse page, not to `next`. An extra step, not harm.
