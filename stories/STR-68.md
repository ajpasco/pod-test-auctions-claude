# STR-68: Seven categories, each with its icon
Requirements: REQ-28, REQ-2, REQ-6, REQ-31
Visible: yes
Product: yes
Files: api/app/schemas/listings.py, api/app/listings/rules.py, api/app/listings/browse.py, api/app/listings/search.py, api/app/db/models.py, api/alembic/versions/**, api/app/seed/**, api/tests/listings/test_categories.py, api/tests/test_migrations.py, api/openapi.json, web/lib/api/generated/**, web/lib/categories.ts, web/tests/categories.test.ts, web/components/catalog-controls/**, web/components/listing-form/**, web/components/icon/**, web/styles/tokens.css, web/e2e/categories.spec.ts, web/e2e/sell-form.spec.ts
## What
- The [category row](../docs/mockup.html#b-browse) starts with "All items" and a grid icon, then Watches, Cameras, Design, Fashion, Cars, Music and Other, each with its own icon. Unselected chips are light grey with no border; the selected one is dark.
- The [Sell form](../docs/mockup.html#s-sell) offers the same seven, from the same one list.
- Existing listings move: Furniture, Lighting and Art to Design; Audio and Instruments to Music; Bicycles and Other to Other. Watches, Cameras and Cars stay, and Fashion starts empty.
- For one release the API still accepts the ten old names on a listing's writes and in the browse filter, and maps each to its new name. Answers give new names only.
## Out of scope
A sample Fashion lot, and photos for the sample lots (D-17). Stopping the old names, which the next release does.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Open the browse page | works | "All items" and the seven chips in order, each with its icon |
| Select Music | works | Former Audio and Instruments lots, the chip dark and the others grey |
| Select Fashion | edge | "No auctions match. Try fewer words or another category." with **Clear filters** |
| The Sell form's list | works | The same seven, in the same order |
| Upgrade a database holding all ten old names | works | Each listing has its new name, and the copy table holds the old |
| Downgrade it again | works | Each listing has its old name back |
| A listing made as Design after the upgrade, then a downgrade | edge | It becomes Furniture; a Fashion one becomes Other |
| Create a listing with "Audio", and filter by "Lighting" | edge | Saved as Music; Design lots returned; the answers name only new names |
| A name that was never a category | fails properly | "Choose a category." |
| Search for "Design" | edge | Former Furniture, Lighting and Art lots |
| Load the sample data | works | Every sample lot has one of the seven |
| A component with its own category list | fails properly | The type check fails |
## Notes
Needs STR-11, STR-15, STR-18 and STR-22.
The one list is `Category` in `api/app/schemas/listings.py`. The front end keeps one constant, checked against the generated type (rule 24 of `rules/nextjs.md`). The migration has a working downgrade.
Open bugs this story fixes: BUG-98. The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.
