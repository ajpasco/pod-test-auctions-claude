# STR-18: Filter and sort auctions
Requirements: REQ-6
Visible: yes
Product: yes
Files: api/app/routers/lots.py, api/app/listings/browse.py, api/tests/listings/test_filters.py, web/app/(public)/page.tsx, web/components/catalog/**, web/components/catalog-controls/**, web/components/lot-card/**, web/components/pager/**, web/lib/api/lots.ts, web/e2e/filters.spec.ts
## What
- Above the [catalog](../docs/mockup.html#v-browse) are a category row, **Show**, **Sort by**, lowest price and highest price, the same for everyone on every view.
- **Show** offers Live, Ending soon (within the hour), [Scheduled](../docs/mockup.html#b-scheduled-list) and [Closed](../docs/mockup.html#b-closed-list). Scheduled cards show their start, and closed cards their status.
- **Sort by** offers Ending soon, Newest, Most bids, Lowest price and Highest price.
- Filters combine, and the page's address keeps them. [Filtered results](../docs/mockup.html#b-search) show the count and **Clear filters**.
- Wrong price bounds show ["Enter a lowest price below the highest."](../docs/mockup.html#b-filter-error)
- With [no match](../docs/mockup.html#b-none): "No auctions match. Try fewer words or another category."
## Out of scope
Text search (STR-19).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Cameras with a highest price of $2,600, on sample data | works | Only the Hasselblad 500C/M |
| Each sort, with ties | works | The right order, the same on every load |
| Each **Show** value | works | Only lots of that status |
| A lot ending in 60 minutes, and in 61 | edge | Only the first is in Ending soon |
| Lowest $3,000 with highest $2,600, and "abc" | fails properly | The message; the typed values and the last results stay |
| Lowest equal to highest | edge | Lots at exactly that price |
| No match, then **Clear filters** | works | The message, then every live lot |
| Reload, Back, and page 2 with filters | edge | The filters are kept |
## Notes
Needs STR-15.
A chosen category keeps its place in the row, and the price fields keep one layout with and without an error (BUG-5).
