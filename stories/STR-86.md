# STR-86: Verification: each revealed maximum with its seal, two Unsold checks in the verifier, and the lost email opens the result
Requirements: REQ-10, REQ-7
Visible: yes
Product: yes
Files: web/components/verify-result/**, web/lib/verify/**, tools/verifier/**, api/app/notify/messages/lost.py, web/e2e/verify-result.spec.ts, web/e2e/verify-each-maximum.spec.ts, web/e2e/lost-email-result.spec.ts, api/tests/notify/test_lost_result_link.py, tools/verifier/unsold.test.mjs
## What
- BUG-194 (audit item 47): a Sold result lists "Revealed maximums", each bid's maximum with whether it matches its seal, newest first, as [v-result](../docs/mockup.html#v-result) draws it: "Bid 9 · Bidder 4 $790 Matches its seal" down to "Bid 1 · Bidder 1 $340 Matches its seal" (REQ-10 AC9, "each revealed maximum and whether it matches its seal"). A bid whose seal does not match shows "No match", as the bid log marks it ([v-log-failed](../docs/mockup.html#v-log-failed)). The five checks, "All 9 maximums match their seals Pass" among them, the winner, final price, winning and runner-up maximums, increment and final fingerprint stay.
- BUG-252 (item 46): the open-source verifier, `tools/verifier/verify.mjs`, prints only the two checks REQ-10 AC9 names for an Unsold log, "Entries are unbroken and in order" and "The rules give no winner", as the page does, with "No bids, so there is no winner or price." (REQ-10 AC5, "gives the same results as the page"). A Sold log still prints all five.
- BUG-162 (item 40): **Verify result** in the lost email ([m-lost](../docs/mockup.html#m-lost)) opens that lot's verified result, the checks running at once, not just the closed lot (REQ-7 AC2; REQ-10 AC9). The address still opens the lot for anyone whose browser cannot run the checks.
## Out of scope
`web/components/closed-result/**` (STR-83) and `web/components/lot-dialog/lot-dialog.tsx` (STR-81): **Verify result** keeps its place; the result opens from the address through `verify-result` itself. The lost notice in the bell, which opens the lot as now. The bid log's own marks (`web/components/bid-log/**`), which already show each maximum.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-10 AC9: Verify result on Sold lot 1254 | works | "Revealed maximums" lists nine rows, newest first, each "Matches its seal", under the five checks (BUG-194) |
| REQ-10 AC9: a Sold log with bid 6's seal changed | fails properly | Bid 6's row shows "No match", the others "Matches its seal", and "Maximums match their seals" fails |
| REQ-10 AC9: a Sold lot with one bid | edge | One row under "Revealed maximums" |
| REQ-10 AC13: a cancelled auction's result | edge | No revealed maximums; they stay sealed |
| REQ-10 AC5: `node tools/verifier/verify.mjs` on Unsold lot 1249's saved log | works | Two lines, "Pass  Entries are unbroken and in order" and "Pass  The rules give no winner", and "No bids, so there is no winner or price." (BUG-252) |
| REQ-10 AC5: the verifier on lot 1254's saved log | works | The same five checks and result as the page |
| REQ-10 AC5: the verifier on an Unsold log with a broken entry | fails properly | "Fail" on "Entries are unbroken and in order", as the page shows |
| REQ-7 AC2: a lost email's Verify result | works | The address opens lot 1254 with its verified result running (BUG-162) |
| REQ-10 AC9: that address opened signed out | works | The same result; checking needs no account |
| REQ-10 AC9: the closed lot's own address | works | The lot, with Verify result not yet opened, as now |
## Notes
Needs none.
Closes BUG-194, BUG-252 and BUG-162: each bug gets its own `Status: fixed` when this story merges (the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card)).
`web/e2e/verify-result.spec.ts` is locked by STR-33; lines 119, 261 and 287 count every list item in the result as 5. If the revealed maximums are a list, change those lines to count the "Checks" list only, with `Test-change: STR-33` and a `Why:` line; no check's assertion changes.
`api/tests/notify/test_close_emails.py:121` (locked by STR-42) checks that the lost email holds `/lots/<n>`; keep that in the new address so it needs no change.
`tools/verifier/verify.test.mjs` (STR-35, STR-36) must keep passing; the two-check case goes in the new `tools/verifier/unsold.test.mjs`.
QA: capture the Sold and the tampered result and the lost email's result at 1280 and 390 beside v-result and v-log-failed, and the verifier's output for lots 1249 and 1254, and cite the paths.
