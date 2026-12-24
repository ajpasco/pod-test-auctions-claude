# BUG-98: Leaving a price field sends you back to page 1 and can lose a category choice

Severity: medium
Category: core-flow
Status: fixed
Workaround: use Back, or the pager, to return to the page you were on.

Found by: .pod/reports/STR-18-review-20261220T220040Z.md, finding 1; .pod/reports/bidding-batch-review-20261221T023852Z.md, finding 7 (set aside)

- `web/components/catalog-controls/catalog-controls.tsx:50` (also lines 27 and 40): leaving a price field always runs `go({})`, which sets page 1 and navigates even when nothing was typed. On page 2 or later, focusing a price field and then tapping a card or the pager, or switching tabs, drops the user to page 1. That breaks STR-18's "page 2 with filters is kept".
- In Safari a chip click does not take focus. With a price typed, the field's blur and the chip each ask the API, and whichever answer arrives last wins, so the category choice can be lost.
- Leaving a typed price for the header's search starts a check with the API, then goes to an address built without the search, so a search sent before that answer arrives is dropped (`catalog-controls.tsx:26-41, 50-53`, `web/components/search-box/search-box.tsx:18-20`). This fix covers it. Also, the search box empties while a lot is open over a searched catalog, and comes back on close.

Fix: do nothing when leaving a price field if the typed prices equal the view's. Add a browser test with these steps.

QA confirmed it in Chromium at 1280 and 390 pixels wide (.pod/reports/STR-18-qa-20261220T220649Z.md, defect 1): from /?sort=most_bids&page=2, click Lowest price, then a blank part of the page, and the page goes to /?sort=most_bids. Sort and filters stay. The Safari case was not tried.

Fixed by STR-68 as the Fix line asks (leaving an untouched price field no longer navigates). The cases with a price typed are BUG-205.
