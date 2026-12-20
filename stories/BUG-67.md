# BUG-67: Two sample lots do not match the mockup

Severity: low
Category: prd

Found by: .pod/reports/STR-14-review-20261220T050257Z.md, finding 1

- The Eames chair is lot 1291 in Chicago, IL in the mockup, described as "Rosewood shells with the original black leather. One button replaced." The sample data gives lot 1305, Grand Rapids, MI and another description.
- The signed screen print is lot 1302 in the mockup. The sample data gives it 1311, and gives 1302 to the Gibson.
- See `api/app/seed/listings.py:52`, `:86` and `:163`. Only local sample data is affected.

Fix: use the mockup's values and give the Gibson a free number. Do it before STR-15, which compares these lots with the mockup.
