role: batch-review
story: bidding
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-21T05:36:30Z
finished: 2026-12-21T05:44:29Z
exit: 0
tokens: input=36 cached=2975742 cache_write=302565 output=44672
turns: 65
cost_usd: 7.22
verdict: pass
commits:
tests:
screenshots:
---
Second batch review of `batch/bidding` against `main`: STR-18, STR-28, STR-19, STR-25, STR-46 and the BUG-110 fix. I read the whole diff file, the trusted stories, rules, PRD and mockup, and the review and QA reports of the six. I ran no tests, because this role is read-only.

There is no critical or high `fix` finding and no invalid locked-test change, so the verdict is `pass`. Three findings go to the founder, two medium `fix` findings go to the backlog, and two are set aside. BUG-110's fix holds: the profile API and page name no writer.

The diff changes no kit file, rule file, agent configuration, `.github/`, `release.config`, check script or `docs/spec.md`. It holds no Alembic revision and does not add "Re-rate every open bug."

One thing to know before the merge: the last full test run at this head had one failure (finding 4). Batch QA's full run comes next and will show whether it recurs.

**Test changes**

test-change: fd3153e valid STR-18 builds Closed and Newest, so only code that refuses them passes the two removed checks. The search check stayed.
test-change: 4b87852 valid The old loop clicked a button that goes away when the last page arrives. Only code that fetches every page unasked passes it reliably. The four checks after the loop are unchanged.
test-change: 3483537 valid Only a ruff wrap of one assertion.
test-change: 75f2983 valid The exact reverse of 3483537, needed so the put-back matches by blob. Its message names 2f48a9c, which is now ea5ae0b.
test-change: ea5ae0b valid The same wrap again. The file is b47b0c9's plus that wrap.
test-change: 2f1c9aa valid STR-25's form replaces STR-16's stand-in line. The bidder must have exactly one textbox, and the other three people still none.
test-change: 3dae663 valid Only adds one test. Nothing skips, returns early or deselects.
test-change: 6766d79 valid A lot's own address opens a modal dialog, so the header behind takes no typing. Every check stays, from `/verify`.
test-change: fc671f8 valid Only code that refuses search passes the removed test.
test-change: cca2a3c valid The same case with `show=closed`. `test_a_search_in_closed_finds_only_closed_lots` covers it.
test-change: abb05c1 valid Only adds one Tab and one focus check.
test-change: f9d5e31 valid Only adds three tests. Both branches of `if (own)` assert.
test-change: 6e3d9da valid The founder changed REQ-9 AC2 first (01b8b23, babf795), so only code that sends a writer passes the old checks. `Why:` names each one, and each is replaced by a stricter check: the exact keys `stars`, `comment`, `month`. The deleted-writer test lost its status-200 check, which loosens nothing, because an error body fails the exact comment list.
977b33e was put back exactly by a570537, so it needs no ruling.

**Founder**

1. STR-46, BUG-110, STR-28 (and STR-33, STR-47 to come) · `api/app/accounts/profiles.py:47-54`, `stories/STR-47.md:17`, `docs/prd.md:500`: rating counts can still name a winner, without any writer's name
Label: founder
Severity: critical
Category: security
Problem:
- Each sale adds one rating to the seller's profile and one to the buyer's, within days of each other.
- Profiles are public and numbered in order (`/api/profiles/1`, `/2`, and so on), so anyone can read them all daily.
- When a buyer's count rises alongside a seller's, the seller's listed sold lots show what that buyer won. After the close, the log reveals that winner's maximum.
- A buyer's unpaid-order count rising 48 hours after a close points the same way.
Reason: it concerns one person's data reaching everyone, so it is not set aside. I put it under 30% likely to be used in a pilot of invited users. It follows from the PRD's privacy table, which makes ratings and unpaid counts public, so the fix role cannot settle it. This merge exposes nothing: no auction can close and no rating can be given yet.
Recommendation: decide before STR-47. I would show on a profile only the ratings an account received as a seller. The other way is to accept it and say so beside "What verification cannot show" in the PRD.

2. STR-19, STR-46 · `api/app/seed/load_test.py:97-122`, `api/app/seed/ratings.py:22`: two stories read rule 5 of `rules/fastapi.md` two ways
Label: founder
Severity: medium
Category: prd
Problem: the load test writes 100,000 auctions straight to the table with no log entries (BUG-107). STR-46 kept the rule, so sample profiles have no ratings (BUG-101). The first batch review asked this, and the PRD records no answer.
Reason: a rule-file exception is yours to give.
Recommendation: no exception. The load test makes its auctions through `scheduling.schedule`, and sample ratings wait for STR-32 and STR-43.

3. STR-28 · `api/app/log/public_log.py:17`, `docs/mockup.html:313`: the bid log shows four entries a page
Label: founder
Severity: low
Category: prd
Problem: the PRD names no page size. Four comes from the mockup's sample line, and a locked privacy test passes only with a page of four to eight. A 200-bid log takes 50 clicks. This is also still unanswered.
Reason: nothing is lost, because **Save log** gives the whole log.
Recommendation: keep four for now.

**Fix (backlog, none blocks)**

4. STR-19 (STR-18 shares the pattern) · `web/components/search-box/search-box.tsx:20` and `:70`, `web/app/(public)/page.tsx:47`, `web/e2e/search.spec.ts:147-156`: text typed while an earlier search is still loading is wiped when that search arrives
Label: fix
Severity: medium
Category: core-flow
Workaround: wait for the results, then type the search again.
Problem:
- The box is made again for each search in the address, and its text starts from the address. So an earlier search landing replaces whatever has been typed since. The price fields are made again the same way.
- This makes a locked test fail by chance. BUG-110's fix report records `e2e/search.spec.ts:147` failing once in the full run (173 of 174) and once in 5 repeats alone, with the box holding the previous text.
- Its review and QA accepted that as unrelated. Nobody filed it, and QA ran only pytest, the profile browser tests and `checks/types`. So no full run is recorded green at this head.
Reason: the cause is certain in the code and matches the recorded failure. I rate it medium, not high, because a rerun passes and batch QA's full run passed 929 of 929 before the fix.
Fix: keep the box mounted with its text in state, and let an arriving address replace the text only when it still equals the last search sent. The test then passes as written, so no test change is needed. File a new bug.

5. STR-25 · `api/app/listings/lot_view.py:72-76`, `stories/STR-51.md`: BUG-104 must be fixed before STR-51, and STR-51 still does not say so
Label: fix
Severity: medium
Category: core-flow
Workaround: sign in, then open the lot.
Problem: for a visitor the join matches every bidder row a deleted account leaves empty, and two such rows give a 500. 01b8b23 edited STR-51 for the ratings wording but added no note or matrix row for this.
Reason: certain in the code. No account can be deleted before STR-51, so medium holds until then.
Fix: fix BUG-104 first in the next batch, or add the note and row to STR-51.

**Set aside**

6. BUG-110 · `web/e2e/profile.spec.ts:199` and `:201`, `web/components/profile/profile.module.css:72-75`, the message of 75f2983: leftovers
Label: set aside
Severity: low
Category: test
Problem: the new test writes two screenshots on every run, as BUG-102 already notes for STR-46. The comment's 4-pixel top margin spaced a writer line that is gone. 75f2983 names a hash from before the history rewrite.
Reason: none does harm. Add the first two to BUG-102.

7. BUG-110 · `api/tests/accounts/test_profiles.py:293-294`, `web/e2e/profile.spec.ts:203-205`: the tests look for the bare words "writer" and "rater" anywhere in the answer
Label: set aside
Severity: low
Category: test
Problem: a listing titled "Vintage typewriter" on that profile would fail them. The load test has such a title (`api/app/seed/load_test.py:49`).
Reason: under 70% likely. The profiles these tests read hold no such title, and the exact-keys check is the real guard.

**Checked, no finding**

- **Earlier findings:** the first batch review's findings 4 to 11 are filed in BUG-93, 95, 98, 104 and 109. I checked each against the diff and agree with them and their ratings.
- **Tests first:** each `Tests:` commit is listed before its code, including 6e3d9da before 05d20fa.
- **Access between accounts:**
  - The lot gives a signed-in person only their own number, standing and maximum.
  - The log and the saved file name nobody and hold no maximum or salt.
  - Comments hold only stars, text and month. The one remaining `writer_name` is the admin-only ratings list.
- **The founder's change:** REQ-9 AC2, REQ-15 AC3, the assumption, the mockup's `v-profile`, STR-46, STR-51 and the README agree. The PRD records both the decision and the approval.
- **Stories in conflict:** none. A cancelled or closed lot offers no bid form, and the leader's raise warning belongs to STR-26.
- **Open bugs:** BUG-95 to BUG-110 are rated within the guide, and each lower core-flow rating has its `Workaround:` line.

**Not checked**

- The reports' passing test counts, and CI's state on the pull request.
- Screenshots.
- What each commit holds on its own, beyond the diff file.
