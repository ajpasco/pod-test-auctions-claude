# BUG-91: A lot opened in its own tab can refuse to close

Severity: medium
Category: core-flow
Workaround: go to the start page's address.

Found by: .pod/reports/STR-16-review-20261220T191233Z.md, finding 2

- Open a card in a new tab, close the lot, then press the browser's Back. The lot shows again, and now Close and Escape do nothing. The dialog also covers the header. Choosing **Sign in** on that lot and then pressing Back leads to the same state.
- Cause: `web/components/lot-dialog/use-close.ts:17-24` takes `history.length > 1` to mean there is a page to go back to, but that length also counts pages ahead.
- It is read from the code. QA should try it in a real browser, on a phone too.

Fix: go back only when there is an earlier entry, for example with `navigation.canGoBack` where the browser has it, and otherwise open the start page. Add a browser test with these steps.
