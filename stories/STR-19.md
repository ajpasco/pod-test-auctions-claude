# STR-19: Search auctions
Requirements: REQ-6, REQ-14, REQ-16
Visible: yes
Product: yes
Files: api/app/listings/search.py, api/app/listings/browse.py, api/app/seed/load_test.py, api/tests/listings/test_search.py, web/app/(public)/page.tsx, web/components/search-box/**, web/components/site-header/**, web/components/catalog-controls/**, web/lib/api/lots.ts, api/app/seed/__main__.py, README.md, web/e2e/search.spec.ts
## What
- The header has a search box from 741 pixels, and a search icon that opens it below that.
- A search looks in title, description, category, lot number and location, within the view being browsed, and combines with the filters.
- [Filtered results](../docs/mockup.html#b-search) and [no results](../docs/mockup.html#b-none) look as they do for filters. **Clear filters** clears the search too.
- `python -m app.seed --load-test` adds 100,000 listings locally, to check the speed.
## Out of scope
Spelling correction and suggestions. The published speed test is STR-55.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| A word from the title, description, category or location | works | The lot is found |
| A lot number | works | That lot comes back |
| Search "leica" in Closed | edge | Only closed lots |
| Search with a category and a price bound | works | Lots that match all three |
| Only spaces, quotes, `%` or `'; --` | edge | No error, and nothing unexpected is listed |
| A word nothing matches | fails properly | The PRD's message with **Clear filters**; the text stays |
| A draft's title | edge | Not found |
| 100,000 listings, 50 searches | edge | 95% answer within 1 second |
| 390, 768 and 1280 pixels | works | Icon at 390; box at 768 and 1280 |
## Notes
Needs STR-18.
In Closed the box's hint reads "Search closed" (BUG-5).
