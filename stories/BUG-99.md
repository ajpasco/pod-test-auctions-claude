# BUG-99: Small gaps in the catalog's filters and sorting

Severity: low
Category: prd

Found by: .pod/reports/STR-18-review-20261220T220040Z.md, findings 2 to 7

- With no live auctions and only **Sort by** changed, the page shows "No auctions match…" with **Clear filters**. REQ-6 AC5 asks for "No live auctions right now." because nothing is searched or filtered (see BUG-88). Cause: `isChosen` counts the sort as a filter (`web/components/catalog/catalog.tsx:49`, `web/components/catalog-controls/view.ts:130`).
- An address edited by hand with reversed or too-large price bounds is refused by the API, and the page shows "We couldn't load auctions." (`web/components/catalog-controls/view.ts:84`, `web/app/(public)/page.tsx:27`). The controls check with the API first, so only an edited link gets there.
- The price message always shows under **Lowest price**, even when only **Highest price** is wrong (`catalog-controls.tsx:102`). The mockup (`b-filter-error`) draws it there.
- Closed and Scheduled default to Ending soon, so the closed lots that ended longest ago come first (`api/app/listings/browse.py:23`). REQ-6 AC3 gives closed lots no other order.
- A lot past its end that the worker has not closed yet is in neither Live nor Closed for a few seconds (`api/app/listings/browse.py:73-76`).
- `web/app/(public)/page.module.css:1`: the `.title` class is no longer used.

Fix: do not count the sort as a filter; show the PRD's own messages for bad bounds in an address; remove the unused class. Ask the founder whether closed lots should list newest first.

Partly fixed by STR-67 (PR #108): the sort no longer counts as a filter. Still open, all outside STR-67's Files: bad bounds in an address (web/lib/api/lots.ts must tell a refusal from a failure), the unused class (page.module.css), the API points, and the founder's question on the closed lots' order (.pod/reports/STR-67-build-20261224T162032Z.md).
