# BUG-62: A reload within half a second of typing loses the last words on Sell

Severity: low
Category: prd
Workaround: wait a moment before reloading.

Found by: .pod/reports/STR-11-review-20261220T035016Z.md, finding E

- The form saves half a second after typing stops (`web/components/listing-form/listing-form.tsx:92`). A faster reload loses the words typed since the last save.

Fix: also save when the page is hidden or left.
