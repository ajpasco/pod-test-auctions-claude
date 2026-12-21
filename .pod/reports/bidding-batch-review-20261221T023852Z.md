role: batch-review
story: bidding
provider: claude
model: claude-fable-5-2
effort: high
sandbox: read
started: 2026-12-21T02:38:53Z
finished: 2026-12-21T02:48:11Z
exit: 0
tokens: input=38 cached=2585417 cache_write=288360 output=52716
turns: 59
cost_usd: 7.24
verdict: pass
commits:
tests:
screenshots:
---
Batch review of `batch/bidding` against `main`: STR-18, STR-28, STR-19, STR-25 and STR-46. I read the whole diff file, the trusted stories, rules, PRD and mockup, and every review and QA report of the five stories. I ran no tests, because this role is read-only.

There is no critical or high `fix` finding and no invalid locked-test change, so the verdict is `pass`. Three findings go to the founder, three `fix` findings (two medium, one low) go to the backlog, and five are set aside. The diff changes no kit file, rule file, agent configuration, `.github/`, `release.config`, check script or `docs/spec.md`. It holds no Alembic revision and does not add "Re-rate every open bug."

**Test changes**

test-change: fd3153e valid STR-18 builds Closed and Newest, so only code that refuses them passes the two removed checks. The search check stayed.
test-change: 4b87852 valid The old loop clicked a button that goes away when the last page arrives. Only code that fetches every page unasked passes it reliably. All four checks after the loop are unchanged.
test-change: 3483537 valid Only a ruff wrap of one assertion.
test-change: 75f2983 valid The exact reverse of 3483537, needed so the put-back matches by blob. Its message names 2f48a9c, which is now ea5ae0b.
test-change: ea5ae0b valid The same wrap again. The final blob 32489a6 is b47b0c9's file plus that wrap.
test-change: 2f1c9aa valid STR-25's form replaces STR-16's stand-in line. The bidder must now have exactly one textbox, and the other three people still none.
test-change: 3dae663 valid Only adds one test. Nothing skips, returns early or deselects.
test-change: 6766d79 valid A lot's own address opens a modal dialog (`web/components/dialog/dialog.tsx:28`), so the header behind takes no typing. `/verify` answers 404 until STR-36, but it still carries the header, and every check stays.
test-change: fc671f8 valid Only code that refuses search passes the removed test.
test-change: cca2a3c valid The same case with `show=closed`. `test_a_search_in_closed_finds_only_closed_lots` now covers it.
test-change: abb05c1 valid Only adds one Tab and one focus check.
test-change: f9d5e31 valid Only adds three tests. Both branches of `if (own)` assert.
977b33e was put back exactly by a570537, so it needs no ruling.

**Founder**

1. STR-46, STR-28 (and STR-32, STR-33, STR-47 to come) · `api/app/accounts/profiles.py:99-104` and `:109-130`, `web/components/profile/profile.tsx:47-53` and `:78`, `docs/prd.md:545`: a comment's name and month, beside the seller's sold lots, can name a lot's winner
Label: founder
Severity: critical
Category: security
Problem:
- A seller's profile lists their sold lots, and each comment shows its writer's name and month.
- When the seller sold one lot around that month, the writer is that lot's winner.
- The lot's public log names the winner as a bidder number, and after the close it reveals that number's maximum.
- The PRD says leaving out the lot keeps a name from a bidder number. With few sales a month it does not, and the sample data has one sale a month.
Reason: it concerns one person's data reaching everyone, so it is not set aside. This merge exposes nothing: no auction can close, no rating can be given, and sample profiles have no comments (BUG-101). The code follows the approved PRD, so the fix role cannot settle it.
Recommendation: decide before STR-47. I would leave the writer's name off comments. The other way is to accept it and say so in the PRD.

2. STR-19, STR-46 · `api/app/seed/load_test.py:97-122`, `api/app/seed/ratings.py:22`: two stories read rule 5 of `rules/fastapi.md` two ways
Label: founder
Severity: medium
Category: prd
Problem: STR-19's load test writes 100,000 auctions straight to the table, with no log entries (BUG-107). STR-46 kept the rule, so its sample data has no sold lots, orders or ratings, and the story's "Sample data supplies ratings here" is unmet (BUG-101).
Reason: each bug asks you separately for the same decision, and a rule-file exception is yours to give.
Recommendation: one answer for both, with no exception. The load test makes its auctions through `scheduling.schedule`, and sample ratings wait for STR-32 and STR-43.

3. STR-28 · `api/app/log/public_log.py:17`, `api/tests/log/test_public_log.py:254-255`, `docs/mockup.html:313`: the bid log shows four entries a page
Label: founder
Severity: low
Category: prd
Problem: the PRD names no page size. Four came from the mockup's sample line and from a locked privacy test, which passes only while the first page of an 8-bid log holds no opened entry. QA needed 11 clicks to read 47 bids. A 200-bid log takes 50.
Reason: nothing is lost, because **Save log** gives the whole log. The size is a product choice nobody made.
Recommendation: keep four for now. For a larger page, approve the test change 977b33e tried, which review rightly refused while code could pass.

**Fix (backlog, none blocks)**

4. STR-25, STR-28 · `web/components/copy-code/copy-code.module.css:21-26`: the receipt's code is not monospaced either
Label: fix
Severity: medium
Category: visual
Problem: REQ-10 AC6 asks for a "copyable, monospaced field". BUG-95 names only the bid log's files, and STR-25's reviews did not raise the receipt.
Reason: certain, and the same cause: `styles/tokens.css` has no mono token.
Fix: add `copy-code` to BUG-95.

5. STR-25 · `api/app/listings/lot_view.py:72-76`, `stories/STR-51.md`: BUG-104 must be fixed before STR-51, and STR-51 does not say so
Label: fix
Severity: medium
Category: core-flow
Workaround: sign in, then open the lot.
Problem: for a visitor the join matches every bidder row a deleted account leaves empty, and two such rows give a 500. STR-51 has no note and no matrix case for it. The workaround does not help a signed-out auditor, who has no account.
Reason: certain in the code. No account can be deleted before STR-51, so medium holds until then.
Fix: fix BUG-104 first in the next batch, or add the note and a matrix row to STR-51.

6. STR-18, STR-25, STR-28, STR-46 · `web/components/bid-form/amount.ts:7`, `web/components/catalog-controls/view.ts:71`, `web/components/lot-card/lot-card.tsx:14` and `:60`, `web/components/bid-log/bid-log-dialog.tsx:9`, `web/components/bid-log/bid-count.tsx:25`, `web/components/profile/profile.tsx:7`: the same logic written again, and the copies already differ
Label: fix
Severity: low
Category: prd
Problem:
- **Typed dollars to cents:** two parsers. The bid form's takes a space after `$` and refuses unsafe numbers. The filter's does neither.
- **Status names:** "Sold", "Unsold" and "Cancelled" are spelled out in the card and in the log dialog, beside the existing `StatusTag`.
- **Bid count wording:** BUG-93 asks for one function in `format.ts`. This batch adds three more copies.
Reason: certain from the code. Nothing reads wrong today.
Fix: widen BUG-93 to one parser in `web/lib/`, one status map and one bid-count function.

**Set aside**

7. STR-18, STR-19 · `web/components/catalog-controls/catalog-controls.tsx:26-41` and `:50-53`, `web/components/search-box/search-box.tsx:18-20`: the price fields and the header's search can cross
Label: set aside
Severity: low
Category: core-flow
Workaround: search again.
Problem: leaving a typed price for the search box starts a check with the API, then goes to an address built without the search. A search sent before that answer arrives is dropped. Also, the box empties while a lot is open over a searched catalog, because the address is then the lot's.
Reason: under 70% likely. The first needs a search typed within one API answer, and BUG-98's fix covers it. The second sits behind a modal dialog and comes back on close.

8. STR-18, STR-19, STR-25, STR-28, STR-46 · `web/e2e/bid-log.spec.ts:22-32` and `:102-113`, `web/e2e/bid.spec.ts:21-45`, `web/e2e/filters.spec.ts:24-60`, `web/e2e/profile.spec.ts:13-48`, `web/e2e/search.spec.ts:21-39`: five more copies of the test helpers
Label: set aside
Severity: low
Category: test
Problem: the SQL runner now has three variants, and `checkScreens` checks three widths in three files and two in the others.
Reason: no check is wrong. The files are locked, so merging the helpers needs a test change that costs more than it saves. The catalog batch review set the same thing aside.

9. STR-25, STR-46 · `web/components/dialog/dialog.tsx:12` and `:56`, `web/components/dialog/dialog.module.css:47-53`, `api/app/accounts/errors.py:145-150`, `web/lib/format.ts:40-52`, `web/components/lot-dialog/lot-dialog.module.css:112-125`, `README.md`: changes outside each story's `Files:`
Label: set aside
Severity: low
Category: prd
Problem: STR-25 changed the shared dialog and the lot dialog's styles. STR-46 added an error class and two formatters. Four stories edited the README.
Reason: not harmful. Rules 25 (FastAPI) and 12 (Next.js) send the error and the formatters to those files. STR-28's log dialog uses the changed `Dialog`, and STR-46's review and QA ran again on the merged result.

10. STR-28 · `web/components/bid-log/log-entry.tsx:47-48`: no test shows an extended entry in the log
Label: set aside
Severity: low
Category: test
Problem: the story says extended entries "appear in their place". Its matrix has no row for one, and QA added one by hand.
Reason: under 70% likely to be wrong. STR-27 makes these entries and gives them their details.

11. STR-28, STR-19, STR-46 · `web/components/bid-log/bid-log.tsx:121`, `api/app/seed/load_test.py:17`, `web/e2e/profile.spec.ts:82-84` and `:113`: leftovers
Label: set aside
Severity: low
Category: test
Problem:
- A comment still reads "47 to 28 of 47", from the 20-entry page.
- The load test imports the private `_keys` from `app/seed/listings.py`.
- The profile test writes screenshots on every run (BUG-102).
Reason: none does harm. I found no debug code, dead code or secrets in the app.

**Checked, no finding**

- **Tests first:** each of the five `Tests:` commits is listed before its story's code, and f9d5e31 before its fix 6762e81.
- **Access between accounts:**
  - The lot gives a signed-in person only their own number, standing and maximum.
  - The log and the saved file name nobody and hold no maximum or salt.
  - The profile holds only what the privacy table gives everyone.
  - Search reaches only lots that have an auction, so no draft.
- **Stories in conflict:** the one merge conflict, in `web/components/lot-dialog/lot-dialog.tsx`, keeps both the profile link and the standing.
- **Open bugs:** BUG-95 to BUG-108 are rated within the guide, and each lower core-flow rating has its `Workaround:` line.

**For the orchestrator**

- BUG-92 still reads as open in full, but STR-25 built its one-snapshot read and ended-lot parts.
- The Review bid part of BUG-1, the receipt-code and log-sides parts of BUG-4, and the category row, price fields and "Search closed" parts of BUG-5 are built and tested here.

**Not checked**

- The build reports' passing test counts.
- Screenshots.
- What each commit holds on its own, beyond the diff file.
