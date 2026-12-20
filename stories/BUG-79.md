# BUG-79: Every sample lot belongs to Theo, but the mockup names other sellers

Severity: low
Category: prd
Status: fixed

Found by: .pod/reports/BUG-67-review-20261220T144731Z.md, finding 3; .pod/reports/BUG-67-fix-20261220T143803Z.md, "Same mistake nearby"

- The mockup gives the Eames chair to Maximiliana Featherstonehaugh and the Porsche to Stuttgart Garage. In the sample data every lot is Theo's (`api/app/seed/listings.py:18`).
- The mockup calls Theo "Lindqvist". The sample account is "Theo Lind".
- Only local sample data is affected. It shows once STR-16 puts the seller on the lot page.

Fix: give the sample lots the mockup's sellers and names. The review says a locked test allows only two sample accounts, from STR-14's build report, so this may need a `Test-change:`.

Fixed by the pull request from `story/BUG-79`. The founder put it in batch 4 on 2026-12-20: "Yes, fix BUG-79 before STR-16, as you recommend." A local database loaded before the fix keeps Theo Lind and the old sellers, so use a new database there (.pod/reports/BUG-79-qa-20261220T151802Z.md, defect 1). "Sold by" is compared on screen in STR-16, which builds it.
