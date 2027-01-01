# BUG-91: A lot opened in its own tab can refuse to close

Severity: medium
Category: core-flow
Status: fixed
Workaround: go to the start page's address.

Found by: .pod/reports/STR-16-review-20261220T191233Z.md, finding 2

- Open a card in a new tab, close the lot, then press the browser's Back. The lot shows again, and now Close and Escape do nothing. The dialog also covers the header. Choosing **Sign in** on that lot and then pressing Back leads to the same state.
- Cause: `web/components/lot-dialog/use-close.ts:17-24` takes `history.length > 1` to mean there is a page to go back to, but that length also counts pages ahead.
- QA confirmed it in Chromium at 1280 and 390 pixels wide (.pod/reports/STR-16-qa-20261220T193323Z.md, defect 1). No real phone was tried.

Fix: go back only when there is an earlier entry, for example with `navigation.canGoBack` where the browser has it, and otherwise open the start page. Add a browser test with these steps.

To be fixed in STR-85 in final check step 3: the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card).

Fixed by PR #185 (STR-85), merged into batch/final-check as 439ff6e: Close and Escape go back only when this tab has an earlier page of this site, otherwise they open the start page, with or without the Navigation API (a marker on each history entry where it is missing). QA ran new tab, Close, Back, Close, Escape and Sign in at 1280 and 390.
