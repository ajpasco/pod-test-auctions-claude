# BUG-88: Small gaps in the live auctions list's paging and empty message

Severity: low
Category: prd

Found by: .pod/reports/STR-15-review-20261220T161124Z.md, findings 2 to 5

- A hand-typed page number of 22 or more digits shows the first page, not the last (`web/app/(public)/page.tsx:17`). QA confirmed it with 25 nines (.pod/reports/STR-15-qa-20261220T161452Z.md, defect 1).
- The count and the lots are read separately (`api/app/listings/browse.py:45` and `:59`). If the last page's only lot closes between them, the page says "No live auctions right now." while page 1 still has lots. A reload corrects it.
- Each visit reads a whole page of lots a second time just to learn the server's time (`web/components/countdown/server-clock.ts:30`).
- "No live auctions right now." is the builder's wording (`web/components/catalog/catalog.tsx:13`). The PRD has none for an empty list. On 2026-12-20 the founder kept it (REQ-6 AC5).

Fix: read the count and the lots in one query or one snapshot, and read the time from an answer with no lots in it.
