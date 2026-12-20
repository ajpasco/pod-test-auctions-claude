# BUG-98: Leaving a price field sends you back to page 1 and can lose a category choice

Severity: medium
Category: core-flow
Workaround: use Back, or the pager, to return to the page you were on.

Found by: .pod/reports/STR-18-review-20261220T220040Z.md, finding 1

- `web/components/catalog-controls/catalog-controls.tsx:50` (also lines 27 and 40): leaving a price field always runs `go({})`, which sets page 1 and navigates even when nothing was typed. On page 2 or later, focusing a price field and then tapping a card or the pager, or switching tabs, drops the user to page 1. That breaks STR-18's "page 2 with filters is kept".
- In Safari a chip click does not take focus. With a price typed, the field's blur and the chip each ask the API, and whichever answer arrives last wins, so the category choice can be lost.

Fix: do nothing when leaving a price field if the typed prices equal the view's. Add a browser test with these steps.
